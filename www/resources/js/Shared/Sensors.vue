<template>
  <div class="text-white">

    <div class="flex flex-col" v-if="websocketStatus && sensors">

      <div class="rounded-2xl px-4 py-2 mb-2" :class="errors.T1 ? 'bg-red-500 animate-pulse' : 'bg-white bg-opacity-10'">
        <div class="text-sm opacity-70">Sonde 1</div>
        <div class="text-4xl font-bold mt-1">{{ sensors.T1 | decimal }}<span class="text-xl font-normal ml-1">°C</span></div>
      </div>

      <div class="rounded-2xl px-4 py-2 mb-2" :class="errors.T2 ? 'bg-red-500 animate-pulse' : 'bg-white bg-opacity-10'">
        <div class="text-sm opacity-70">Sonde 2</div>
        <div class="text-4xl font-bold mt-1">{{ sensors.T2 | decimal }}<span class="text-xl font-normal ml-1">°C</span></div>
      </div>

      <div class="text-center text-sm opacity-70 py-1 mb-2">Consigne {{ bath_temperature | decimal }} °C</div>

      <div class="flex items-center rounded-2xl bg-white bg-opacity-10 px-4 py-2 mb-2">
        <span class="rounded-full w-4 h-4 mr-3 flex-shrink-0" :class="door === null ? 'bg-gray-400' : door ? 'bg-green-400' : 'bg-red-400'"/>
        <div>
          <div class="text-sm opacity-70">Capot</div>
          <div class="text-lg font-semibold mt-1">{{ door === null ? '—' : door ? 'Fermé' : 'Ouvert' }}</div>
        </div>
      </div>

      <div class="flex items-center rounded-2xl bg-white bg-opacity-10 px-4 py-2">
        <span class="rounded-full w-4 h-4 mr-3 flex-shrink-0" :class="boiler ? 'bg-yellow-400' : 'bg-gray-400'"/>
        <div>
          <div class="text-sm opacity-70">Chauffe</div>
          <div class="text-lg font-semibold mt-1">{{ boiler === null ? '—' : boiler ? 'Demandée' : 'Non demandée' }}</div>
        </div>
      </div>

    </div>

    <div class="flex flex-col h-full justify-center items-center" v-else>
      <svg xmlns="http://www.w3.org/2000/svg" class="h-10 w-10 animate-spin" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
      </svg>
      <span class="text-sm text-center mt-3 opacity-70">En attente des sondes</span>
    </div>

  </div>
</template>

<script>

import { computeAlarms } from '@/lib/alarms'

export default {

  data() {
    return {
      form: null,
      websocketStatus: false,
      sensors: null,
      statusTimer: null,
      errors: {
        T1: false,
        T2: false,
        temp: {
          toHigh: false,
          toLow: false,
          diff: false,
        },
      }
    }
  },

  computed: {
    // Suit les changements de consigne et de compte sans recharger l'écran.
    bath_temperature() {
      return this.$page.props.account.bath_temperature;
    },
    door() {
      return this.$store.state.door;
    },
    boiler() {
      return this.$store.state.boiler;
    }
  },

  sockets:  {
    connect: function() {
      console.log("Socket connected from Sensors component");
      this.websocketStatus = true;
      this.listen();
      // La demande peut se perdre (ardbox pas encore reliée) : on insiste tant
      // que le capot est inconnu, sinon sa première fermeture serait ignorée.
      this.askStatus();
      clearInterval(this.statusTimer);
      this.statusTimer = setInterval(this.askStatus, 10000);
    },
    disconnect: function() {
      console.log("Socket disconnected from Sensors component");
      this.websocketStatus = false;
      clearInterval(this.statusTimer);
      this.stopListening();
      this.$store.commit('door', null);
      this.$store.commit('boiler', null);
    }
  },

  filters: {
    decimal: function (value) {
      return parseFloat(value).toFixed(1);
    }
  },

  beforeDestroy() {
    clearInterval(this.statusTimer);
  },

  methods: {

    // L'Ardbox ne signale que les changements : on lui demande où elle en est.
    // Jamais pendant un bain, qu'un capot signalé ouvert arrêterait.
    askStatus() {
      if (this.door === null && !this.$store.state.running) {
        this.$socket.emit('getStatus', { getStatus: true });
      }
    },

    checkAlarms() {

      const alarms = computeAlarms(this.sensors, this.bath_temperature);

      this.errors.T1 = alarms.T1;
      this.errors.T2 = alarms.T2;
      this.errors.temp.toHigh = alarms.toHigh;
      this.errors.temp.toLow = alarms.toLow;
      this.errors.temp.diff = alarms.diff;

      this.$socket.emit('alarm', {
        temp: {
          toHigh: this.errors.temp.toHigh, 
          toLow: this.errors.temp.toLow, 
          diff: this.errors.temp.diff,
        },
      });

    },

    listen() {

      console.log("Start listening from Sensors component");

      this.sockets.subscribe('sensors', (data) => {
          this.sensors = data;
          this.checkAlarms();
      });

      this.sockets.subscribe('door', (data) => {
          this.$store.commit('door', data.door);
      });

      this.sockets.subscribe('boiler', (data) => {
          this.$store.commit('boiler', data.boiler);
      });

      this.sockets.subscribe('/syncFromManager', (data) => {
          this.synchronize(data);
      });
/*
      this.sockets.subscribe('/setSettings', (data) => {
        this.bath_temperature = data.Tboiler;
      });

      this.sockets.subscribe('settings', (data) => {
        this.bath_temperature = data.Tboiler;
      });

      this.$socket.emit('getSettings', {getSettings: true});
*/
    },

    stopListening() {

      console.log("Stop listening from Sensors component");

      this.sockets.unsubscribe('sensors');
      this.sockets.unsubscribe('door');
      this.sockets.unsubscribe('boiler');
      this.sockets.unsubscribe('/syncFromManager');
      //this.sockets.unsubscribe('/setSettings');
      //this.sockets.unsubscribe('settings');

    },

    synchronize(data) {

      console.log("Start synchro from Sensors");

      console.log(data);

      // Push data on device
      fetch(route('api.synchronize'), {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(data)
      })
      .then(response => response.json())
      .then(data => {
        console.log(data);
        this.$socket.emit('syncFromDevice', data);
        console.log("Stop synchro from Sensors");
      });

    },

  },
  
}
</script>
