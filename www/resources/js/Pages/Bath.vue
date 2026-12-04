<template>

  <div class="w-full flex flex-col flex-1 min-h-0 p-4 text-center">

    <div class="flex flex-shrink-0 items-stretch h-28">

      <div class="card flex flex-col justify-center w-40 flex-shrink-0">
        <div class="text-sm text-gray-500">Durée du bain</div>
        <div class="text-3xl font-bold mt-2">{{ $page.props.account.bath_duration }} <span class="text-lg font-normal">min</span></div>
      </div>

      <div class="card flex flex-col justify-center flex-1 mx-3" :class="{'bg-red-500 text-white animate-pulse': errors.time}">
        <div class="text-sm" :class="errors.time ? 'text-white' : 'text-gray-500'">{{ errors.time ? 'Durée dépassée' : 'Temps écoulé' }}</div>
        <div class="text-6xl font-bold mt-1">{{ elapsed_time }}</div>
      </div>

      <div class="card w-44 flex-shrink-0 overflow-y-auto py-2">
        <div class="flex flex-col justify-center min-h-full">
          <div v-for="palette in palettes" :key="palette.id" class="text-lg font-semibold py-1">{{ palette.number }}</div>
        </div>
      </div>

    </div>

    <div class="flex-shrink-0 h-3 mt-3 rounded-full bg-gray-300 overflow-hidden">
      <div class="h-full rounded-full" :class="errors.time ? 'bg-red-500' : 'bg-green-500'" :style="{ width: progress + '%' }"></div>
    </div>

    <div class="card flex-1 min-h-0 relative mt-3">
      <div class="absolute inset-2">
        <canvas id="bathChart"></canvas>
      </div>
    </div>

    <button type="button" @click="stop" class="btn flex-shrink-0 h-24 mt-3 bg-red-600 text-white text-3xl font-bold uppercase tracking-wide shadow-lg focus:outline-none">
      <span class="w-7 h-7 rounded bg-white mr-4"></span>
      Arrêt manuel
    </button>

  </div>

</template>

<script>

  import Layout from '@/Shared/Layout'
  import { isOvertime } from '@/lib/duration'

  import moment from "moment/moment";
  moment.locale("fr");

  import { Chart, registerables } from "chart.js";
  Chart.register(...registerables);

  export default {

    layout: Layout,

    components: {
    },

    props: {
      bath: Object,
      palettes: Array,
    },

    mounted() {
      this.listen();
      this.timer();
      this.measures();
      this.initChart();
      this.$socket.emit('start', true);
      this.$store.commit('running', true);
    },

    data() {
      return {
        form: this.$inertia.form(),
        errors: {
          time: false,
        },
        chart: null,
        sensors: null,
        door: false,
        boiler: false,
        measuresInterval: null,
        timerInterval: null,
        counter: 0,
        finishing: false,
        elapsed_time: '00:00',
      }
    },

    computed: {
      // Avancement du bain, en pourcentage de la durée prévue
      progress() {
        const total = parseFloat(this.$page.props.account.bath_duration) * 60;
        return total > 0 ? Math.min(100, this.counter / total * 100) : 0;
      },
    },

    methods: {

      alert() {
        this.$socket.emit('timeout', true);
      },

      listen() {

        this.sockets.subscribe('sensors', (data) => {
            this.sensors = data;
        });
        this.sockets.subscribe('door', (data) => {
            this.door = data.door;
            if(!this.door) this.stop();
        });
        this.sockets.subscribe('boiler', (data) => {
            this.boiler = data.boiler;
        });

      },

      stopListening() {
        console.log("Bath : Stop listening");
        this.sockets.unsubscribe('sensors');
        this.sockets.unsubscribe('door');
        this.sockets.unsubscribe('boiler');
      },

      updateChart() {
        this.chart.data.labels.push(this.elapsed_time);
        this.chart.data.datasets[0].data.push(this.sensors.T1);
        this.chart.data.datasets[1].data.push(this.sensors.T2);
        this.chart.data.datasets[2].data.push(this.boiler);
        this.chart.update();
      },

      measures(every = 30) {
        this.measuresInterval = setInterval(function(){

          // Aucune mesure tant que les sondes n'ont rien envoyé
          if (!this.sensors) return;

          this.updateChart();

          if (this.bath) {
            axios.post(route('baths.measure', this.bath.id), {
              sensor_1: this.sensors.T1,
              sensor_2: this.sensors.T2,
              door: this.door,
              boiler: this.boiler,
              elapsed_time: this.elapsed_time
            });
          }

        }.bind(this), every * 1000);
      },

      timer() {

        this.timerInterval = setInterval(function(){

          ++this.counter;

          this.elapsed_time = moment("2015-01-01").startOf('day').seconds(this.counter).format('mm:ss');

          this.$socket.emit('processing', {
            'palettes': this.palettes,
            'bath': this.bath.number,
            'elapsed_time': this.elapsed_time,
          });

          this.errors.time = isOvertime(this.counter, this.$page.props.account.bath_duration);

          if(this.errors.time) this.alert(); 

        }.bind(this), 1000);

      },

      stop() {

        // Un seul enregistrement de fin de bain à la fois (bouton + capot)
        if (this.finishing) return;

        // STOP INTERVALS
        clearInterval(this.timerInterval);
        this.timerInterval = null;
        clearInterval(this.measuresInterval);
        this.measuresInterval = null;

        // RESET
        this.counter = 0;

        // UPDATE BATH
        if(this.bath) {
          this.finishing = true;
          this.form.put(route('baths.finish', this.bath.id), {
            preserveScroll: true,
            onFinish: () => {
              // En cas d'échec, le bouton d'arrêt reste utilisable
              this.finishing = false;
            },
            onSuccess: () => {
              this.$socket.emit('stop', true);
              this.$store.commit('running', false);
              this.stopListening();
              console.log('Bath stopped.');
            }
          });
        }

        //this.$socket.emit('stop', true);

      },

      initChart() {
        // CHART
        var ctx = document.getElementById("bathChart");
        this.chart = new Chart(ctx, {
          type: "line",
          data: {
            labels: [],
            datasets: [
              {
                label: "T1",
                yAxisID: 'A',
                data: [],
                borderColor: "#0284c7",
                backgroundColor: "#0284c7",
                tension: 0.4
              },
              {
                label: "T2",
                yAxisID: 'A',
                data: [],
                borderColor: "#ea580c",
                backgroundColor: "#ea580c",
                tension: 0.4,
              },
              {
                  label: "Chaudière",
                  yAxisID: 'B',
                  data: [],
                  borderColor: '#cbd5e1',
                  backgroundColor: 'rgba(148, 163, 184, 0.15)',
                  borderDash: [10,5],
                  pointRadius: 0,
                  fill: true,
                  tension: 0,
              }
            ]
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
              A: {
                  type: 'linear',
                  position: 'left',
              },
              B: {
                  type: 'linear',
                  beginAtZero: true,
                  position: 'right',
                  ticks: {
                      display: false,
                      max: 1,
                      min: 0
                  }
              }
            }
          }
        });
      },


    },

    beforeDestroy() {
      if(this.timerInterval || this.measuresInterval)
        this.stop();
    },


  }
</script>