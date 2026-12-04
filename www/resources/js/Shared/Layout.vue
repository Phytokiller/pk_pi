<template>
  <div>
    <portal-target name="dropdown" slim />
    <div class="md:flex md:flex-col">
      <div class="md:h-screen md:flex md:flex-col">
        <div class="flex flex-shrink-0 h-16" v-if="!running">
          <inertia-link class="bg-indigo-900 w-56 flex-shrink-0 flex items-center justify-center text-white text-xl font-semibold" href="/">
            <logo class="fill-white inline-block mr-2"/> Station
          </inertia-link>
          <div class="bg-white border-b flex-1 min-w-0 px-4 flex justify-between items-center">

            <dropdown v-if="$page.props.accounts.length > 1" class="min-w-0 mr-4" placement="bottom-start">
              <div class="pressable flex items-center h-12 px-4 rounded-xl bg-gray-100 select-none">
                <span class="font-semibold text-lg truncate max-w-xs">{{ $page.props.account.name }}</span>
                <svg xmlns="http://www.w3.org/2000/svg" class="h-6 w-6 ml-2 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
                </svg>
              </div>
              <div slot="dropdown" class="mt-2 p-2 w-80 max-h-96 overflow-y-auto shadow-2xl bg-white border rounded-2xl">
                <inertia-link v-for="account in $page.props.accounts" :key="account.id" v-if="account.id != $page.props.account.id" class="pressable text-left text-lg block w-full min-h-0 py-4 px-4 rounded-xl border-b border-gray-100" :href="route('accounts.switch', account.id)" method="put" as="button">{{ account.name }}</inertia-link>
              </div>
            </dropdown>
            <span v-else class="font-semibold text-lg truncate mr-4">{{ $page.props.account.name }}</span>

            <dropdown v-if="$page.props.users.length > 1" class="flex-shrink-0" placement="bottom-end">
              <div class="pressable flex items-center h-12 px-4 rounded-xl bg-gray-100 select-none">
                <svg xmlns="http://www.w3.org/2000/svg" class="h-6 w-6 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
                </svg>
                <span class="font-semibold text-lg whitespace-nowrap">{{ $page.props.user.name }}</span>
                <svg xmlns="http://www.w3.org/2000/svg" class="h-6 w-6 ml-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7" />
                </svg>
              </div>
              <div slot="dropdown" class="mt-2 p-2 w-72 max-h-96 overflow-y-auto shadow-2xl bg-white border rounded-2xl">
                <inertia-link v-for="user in $page.props.users" :key="user.id" v-if="user.id != $page.props.user.id" class="pressable text-left text-lg block w-full py-4 px-4 rounded-xl border-b border-gray-100" :href="route('users.switch', user.id)" method="put" as="button">{{ user.name }}</inertia-link>
              </div>
            </dropdown>
            <span v-else class="font-semibold text-lg whitespace-nowrap">{{ $page.props.user.name }}</span>

          </div>
        </div>

        <div class="md:flex md:flex-grow md:overflow-hidden">
          <div class="bg-indigo-800 flex-shrink-0 w-56 p-3 overflow-y-auto flex flex-col">
            <sensors class="flex-1"/>
            <clock class="text-white text-center py-2"/>
            <inertia-link v-if="!running" :href="route('settings')" class="pressable flex flex-shrink-0 items-center justify-center h-14 rounded-2xl bg-white bg-opacity-10 text-white text-lg font-semibold">
              <svg xmlns="http://www.w3.org/2000/svg" class="h-6 w-6 mr-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 6V4m0 2a2 2 0 100 4m0-4a2 2 0 110 4m-6 8a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4m6 6v10m6-2a2 2 0 100-4m0 4a2 2 0 110-4m0 4v2m0-6V4" />
              </svg>
              Paramètres
            </inertia-link>
          </div>
          <div class="md:flex-1 min-w-0 overflow-y-auto flex flex-col items-center justify-center" scroll-region>
            <flash-messages />
            <slot/>
          </div>
        </div>

      </div>
    </div>
  </div>
</template>

<script>

import Logo from '@/Shared/Logo'
import Sensors from '@/Shared/Sensors'
import Clock from '@/Shared/Clock'
import Dropdown from '@/Shared/Dropdown'
import FlashMessages from '@/Shared/FlashMessages'

export default {

  components: {
    Dropdown,
    FlashMessages,
    Logo,
    Sensors,
    Clock,
  },

  computed: {
    running () {
      return this.$store.state.running
    }
  },

/*
  sockets:  {
    connect: function() {
      this.sockets.subscribe('/syncFromManager', (data) => {
          this.synchronize(data);
      });
    },
    disconnect: function() {
      this.sockets.unsubscribe('/syncFromManager');
    }
  },
*/

  methods: {

/*
    synchronize(data) {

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
      });

    },
*/

  }
  
}
</script>
