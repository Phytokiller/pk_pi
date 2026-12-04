import Vue from 'vue'
import Vuex from 'vuex'

Vue.use(Vuex);

export const store = new Vuex.Store({

  state () {
      return {
          palettes: [],
          running: false,
          // Dernier état signalé par l'Ardbox, null tant qu'elle n'a rien dit
          door: null,
          boiler: null,
      }
  },

  mutations: {

    selected(state, palettes) {
      state.palettes = palettes
    },

    running(state, status) {
      state.running = status
    },

    door(state, closed) {
      state.door = closed
    },

    boiler(state, demand) {
      state.boiler = demand
    }

  }
  
})