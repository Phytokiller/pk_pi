<template>
  <div>
    <div class="text-2xl font-semibold">{{ time }}</div>
    <div class="text-sm opacity-70 mt-1">{{ date }}</div>
  </div>
</template>

<script>

  import * as moment from "moment/moment";
  moment.locale("fr");

  export default {
    name: "Clock",
    data: function() {
      return {
        time: null,
        date: null
      };
    },
    created() {
      this.getNow();
      setInterval(this.getNow, 1000);
    },
    methods: {
      getNow: function() {
        this.time = moment().format("HH:mm");
        this.date = moment().format("ddd D MMMM");
      }
    }
  };

</script>