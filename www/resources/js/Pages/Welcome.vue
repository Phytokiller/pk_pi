<template>
  <div class="w-full flex flex-col flex-1 min-h-0 p-4 text-center">

    <div class="text-sm font-semibold uppercase tracking-wider text-gray-500 mb-2">Sélection des palettes</div>

    <div class="flex items-stretch flex-shrink-0">

      <!-- PREVIOUS CHEVRON -->
      <component :is="palettes.prev_page_url ? 'inertia-link' : 'div'" :href="palettes.prev_page_url" class="card flex flex-shrink-0 items-center justify-center w-24" :class="palettes.prev_page_url ? 'pressable' : 'opacity-30'" aria-label="Palette précédente">
        <svg xmlns="http://www.w3.org/2000/svg" class="h-14 w-14" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7" />
        </svg>
      </component>

      <!-- CURRENT PALETTE -->
      <div class="flex-1 min-w-0 mx-3">
        <button v-for="palette in palettes.data" :key="palette.id" type="button" @click="select(palette)" class="card pressable w-full h-36 flex flex-col items-center justify-center border-2 border-indigo-300 focus:outline-none">
          <span class="text-4xl font-bold text-indigo-900">{{ palette.number }}</span>
          <span v-if="palette.bath.length > 0" class="mt-2 px-3 py-1 rounded-full text-sm font-semibold bg-yellow-100 text-yellow-800">Traitée le {{ palette.bath[0].created_at_formated }}</span>
          <span v-else class="mt-2 px-3 py-1 rounded-full text-sm font-semibold bg-green-100 text-green-800">Non traitée</span>
          <span class="mt-2 text-sm text-indigo-600 font-semibold">+ Toucher pour ajouter</span>
        </button>
      </div>

      <!-- NEXT CHEVRON -->
      <component :is="palettes.next_page_url ? 'inertia-link' : 'div'" :href="palettes.next_page_url" class="card flex flex-shrink-0 items-center justify-center w-24" :class="palettes.next_page_url ? 'pressable' : 'opacity-30'" aria-label="Palette suivante">
        <svg xmlns="http://www.w3.org/2000/svg" class="h-14 w-14" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7" />
        </svg>
      </component>

    </div>

    <div v-if="selected.length > 0" class="flex flex-1 flex-col min-h-0 mt-4">
      <div class="text-sm font-semibold uppercase tracking-wider text-gray-500 mb-2">Palettes sélectionnées ({{ selected.length }})</div>
      <div class="flex-1 min-h-0 overflow-y-auto">
        <div class="flex flex-wrap justify-center">
          <button v-for="(palette, index) in selected" :key="palette.id" type="button" @click="deselect(index)" class="card pressable flex items-center h-16 pl-5 pr-3 m-1 text-2xl font-semibold focus:outline-none">
            {{ palette.number }}
            <span class="ml-3 flex items-center justify-center w-10 h-10 rounded-full bg-red-100 text-red-600">
              <svg xmlns="http://www.w3.org/2000/svg" class="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </span>
          </button>
        </div>
      </div>
    </div>

    <div v-else class="flex flex-1 items-center justify-center text-lg text-gray-500">Aucune palette sélectionnée.</div>

    <div class="flex flex-shrink-0 items-stretch h-24 mt-3" v-if="selected.length > 0">

      <label for="mode" class="card pressable flex flex-shrink-0 items-center w-64 px-4 mr-3 text-left">
        <div class="relative flex-shrink-0">
          <input id="mode" type="checkbox" v-model="mode" class="sr-only" />
          <div class="track w-16 h-9 rounded-full bg-gray-300"></div>
          <div class="dot absolute w-7 h-7 bg-white rounded-full shadow top-1 left-1"></div>
        </div>
        <div class="ml-3">
          <div class="text-lg font-semibold">Automatique</div>
          <div class="text-sm text-gray-500 mt-1" :class="{ 'animate-pulse': mode }">{{ mode ? 'Attend le capot' : 'Désactivé' }}</div>
        </div>
      </label>

      <button type="button" @click="start" class="btn flex-1 bg-green-600 text-white text-3xl font-bold uppercase tracking-wide shadow-lg focus:outline-none">
        <svg xmlns="http://www.w3.org/2000/svg" class="h-9 w-9 mr-3" viewBox="0 0 20 20" fill="currentColor"><path d="M6 4l10 6-10 6V4z" /></svg>
        Démarrer
      </button>
    </div>

  </div>
</template>

<script>

  import Layout from '@/Shared/Layout'
  import Pagination from '@/Shared/Pagination'

  export default {

    layout: Layout,

    props: {
      default: Array,
      palettes: Object,
    },

    components: {
      Pagination,
    },

    data() {
      return {
        selected: this.default,
        mode: true,
      }
    },

    mounted() {

      // If none selected get default palettes
      this.selected = (this.$store.state.palettes.length >= 1) ? this.$store.state.palettes : this.default;

      this.listen();

    },

    watch: {
      mode: function (newMode, oldMode) {
        if(newMode)
          this.listen();
        else
          this.stopListening();
      }
    },

    methods: {
      
      select(palette) {
        this.selected.push(palette);
        this.$store.commit('selected', this.selected);
      },

      deselect(index) {
        this.selected.splice(index, 1);
        this.$store.commit('selected', this.selected);
      },

      start() {
        let form = this.$inertia.form({'palettes': this.selected});
        form.post(route('baths.store'));
      },

      listen() {
        console.log('Welcome : Start listening from door.')
        this.sockets.subscribe('door', (data) => {
            this.door = data.door;
            if(this.door && this.selected.length > 0) this.start();
        });
      },

      stopListening() {
        console.log('Welcome : Stop listening from door.')
        this.sockets.unsubscribe('door');
      },

    }

  }
</script>


<style scoped>

  .track, .dot {
    transition: transform 150ms ease-out, background-color 150ms ease-out;
  }

  input:checked ~ .track {
    background-color: #16a34a;
  }

  input:checked ~ .dot {
    transform: translateX(1.75rem);
  }

</style>