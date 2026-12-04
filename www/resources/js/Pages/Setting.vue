<template>
  <div class="w-full flex flex-col flex-1 min-h-0 p-4">

    <div class="flex flex-shrink-0 items-center justify-between mb-4">
      <h1 class="text-2xl font-bold">Paramètres de la station</h1>
      <inertia-link :href="route('welcome')" class="btn btn-secondary">Fermer</inertia-link>
    </div>

    <div v-if="settingsreceived" class="flex-shrink-0">
      <div class="grid grid-cols-3 gap-3">
        <div class="card p-3 station-number">
          <label class="block mb-3 text-center text-gray-600">Offset sonde 1 (°C)</label>
          <vue-number-input v-model="form.T1offset" :step="0.1" :min="-20" :max="20" controls size="large"></vue-number-input>
        </div>
        <div class="card p-3 station-number">
          <label class="block mb-3 text-center text-gray-600">Offset sonde 2 (°C)</label>
          <vue-number-input v-model="form.T2offset" :step="0.1" :min="-20" :max="20" controls size="large"></vue-number-input>
        </div>
        <div class="card p-3 station-number">
          <label class="block mb-3 text-center text-gray-600">Chaudière (°C)</label>
          <vue-number-input v-model="form.Tboiler" :step="0.1" :min="0" :max="100" controls size="large"></vue-number-input>
        </div>
      </div>
      <button @click="updateSettings" type="button" class="btn btn-primary w-full h-16 mt-4">Enregistrer les réglages</button>
    </div>

    <div v-else class="card flex flex-shrink-0 items-center justify-center h-32 text-lg text-gray-500">
      <span class="animate-pulse">En attente des informations de la chaudière.</span>
    </div>

    <div class="flex-1"></div>

    <div class="flex-shrink-0 text-sm font-semibold uppercase tracking-wider text-gray-500 mb-2">Système</div>
    <div class="grid grid-cols-2 gap-3 flex-shrink-0">
      <button @click="confirmThen('reboot', sendRebootCmd)" type="button" class="btn h-20" :class="pending === 'reboot' ? 'bg-red-600 text-white' : 'btn-secondary'">
        <svg xmlns="http://www.w3.org/2000/svg" class="h-7 w-7 mr-3 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
        </svg>
        {{ pending === 'reboot' ? 'Toucher pour confirmer' : 'Redémarrer la station' }}
      </button>
      <button @click="confirmThen('update', sendUpdateCmd)" type="button" class="btn h-20" :class="pending === 'update' ? 'bg-red-600 text-white' : 'btn-secondary'">
        <svg xmlns="http://www.w3.org/2000/svg" class="h-7 w-7 mr-3 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
        </svg>
        {{ pending === 'update' ? 'Toucher pour confirmer' : 'Mise à jour système' }}
      </button>
    </div>

  </div>
</template>

<script>

  import Layout from '@/Shared/Layout'
  import VueNumberInput from '@chenfengyuan/vue-number-input';

  export default {

    layout: Layout,

    props: {
      settings: Object,
      account: Object,
    },

    components: {
      VueNumberInput
    },

    data() {
      return {
        settingsreceived: false,
        pending: null,
        pendingTimer: null,
        form: this.$inertia.form({
          T1offset: parseFloat(this.settings.offset_T1),
          T2offset: parseFloat(this.settings.offset_T2),
          Tboiler: parseFloat(this.account.bath_temperature),
        }),
      }
    },

    mounted() {

      this.sockets.subscribe('settings', (data) => {

          console.log('Settings : subscribe to settings channel.');

          this.form.T1offset = parseFloat(data.T1offset);
          this.form.T2offset = parseFloat(data.T2offset);
          this.form.Tboiler = parseFloat(data.Tboiler);
          this.settingsreceived = true;

      });

      console.log('Settings : get settings from arduino.');
      this.$socket.emit('getSettings', {getSettings: true});

    },

    methods: {

      updateSettings() {

        console.log('Settings : update settings.');
        this.form.put(route('settings.update'), {
          preserveScroll: true,
          onSuccess: () => {
            console.log('Settings : Settings updated. Emit settings to arduino.');
            this.$socket.emit('setSettings', this.form);
          },
        });

      },

      // Redémarrage et mise à jour demandent un second appui dans les 4 secondes
      confirmThen(name, action) {
        clearTimeout(this.pendingTimer);
        if (this.pending === name) {
          this.pending = null;
          action();
          return;
        }
        this.pending = name;
        this.pendingTimer = setTimeout(() => { this.pending = null; }, 4000);
      },

      sendRebootCmd() {
        this.$socket.emit('system', { cmd: 'sudo reboot'} );
      },

      sendUpdateCmd() {
        this.$socket.emit('system', { cmd: 'sudo systemctl restart pk_server.service && sudo systemctl restart pk_client_ardbox.service && sudo systemctl restart pk_chromium.service'} );
      },

      stopListening() {
        console.log("Setttings : Stop listening");
        this.sockets.unsubscribe('settings');
      },


    },

    beforeDestroy() {
      clearTimeout(this.pendingTimer);
      this.stopListening();
    },

  }

</script>