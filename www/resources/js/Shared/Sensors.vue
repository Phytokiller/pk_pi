<template>
  <div class="text-white">

    <div class="flex flex-col text-2xl" v-if="websocketStatus && sensors">

        <div class="py-4 px-4 border-b border-indigo-400" :class="{'bg-red-400 animate-pulse': errors.T1}">
          T1:  {{ sensors.T1 | decimal }}°C
        </div>

        <div class="py-4 px-4 border-b border-indigo-400" :class="{'bg-red-400 animate-pulse': errors.T2}">
          T2:  {{ sensors.T2 | decimal }}°C
        </div>

        <div class="py-4 px-4 border-b border-indigo-400">
          <span v-if="door" class="rounded-full inline-block mr-2 w-3 h-3 bg-green-500"/>
          <span v-else class="rounded-full inline-block mr-2 w-3 h-3 bg-red-400"/>
          Capot
        </div>

        <div class="py-4 px-4 border-b border-indigo-400">
          <span v-if="boiler" class="rounded-full inline-block mr-2 w-3 h-3 bg-green-500"/>
          <span v-else class="rounded-full inline-block mr-2 w-3 h-3 bg-red-400"/>
          Chaudière
        </div>

    </div>

    <div class="flex flex-col h-full justify-center items-center" v-else>
      <svg xmlns="http://www.w3.org/2000/svg" class="h-6 w-6 animate-spin" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
      </svg>
      <span class="text-xs text-center mt-2 opacity-60">
        En attente des sondes
      </span>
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
      door: false,
      boiler: false,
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
    }
  },

  sockets:  {
    connect: function() {
      console.log("Socket connected from Sensors component");
      this.websocketStatus = true;
      this.listen();
    },
    disconnect: function() {
      console.log("Socket disconnected from Sensors component");
      this.websocketStatus = false;
      this.stopListening();
    }
  },

  filters: {
    decimal: function (value) {
      return parseFloat(value).toFixed(1);
    }
  },

  methods: {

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
          this.door = data.door;
      });

      this.sockets.subscribe('boiler', (data) => {
          this.boiler = data.boiler;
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
