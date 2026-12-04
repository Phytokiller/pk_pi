<template>
  <div class="w-full min-h-screen flex items-center justify-center p-8 text-center">
    <div class="card max-w-xl p-8">
      <h1 class="text-2xl font-bold mb-4">Aucun compte sur cette station</h1>
      <p class="text-lg leading-relaxed">La station n'a pas de compte enregistré. Vous devez synchroniser votre compte depuis le manager.</p>
      <div class="mt-6 inline-flex items-center px-4 py-3 rounded-full bg-gray-100 text-lg">
        <span class="w-4 h-4 rounded-full mr-3" :class="websocketStatus ? 'bg-green-500' : 'bg-red-400'"></span>
        Connexion avec le manager : {{ websocketStatus ? 'OK' : 'Pas de connexion' }}
      </div>
    </div>
  </div>
</template>

<script>

  export default {

    data() {
      return {
        form: null,
        websocketStatus: false,
      }
    },

    sockets:  {
      connect: function() {
        console.log("socket connected");
        this.websocketStatus = true;
        this.listen();
      },
      disconnect: function() {
        console.log("socket disconnected");
        this.websocketStatus = false;
        this.stopListening();
      }
    },

    methods: {

      listen() {

        this.sockets.subscribe('/syncFromManager', (data) => {
            this.synchronize(data);
        });

      },

      stopListening() {

        this.sockets.unsubscribe('/syncFromManager');

      },

      synchronize(data) {

        console.log(data);

        // Push data on device
        fetch(route('api.synchronize'), {
            method: 'PUT',
            headers: {
              'Content-Type': 'application/json',
            },
            body: JSON.stringify(data),
        })
        .then((response) => response.json())
        .then(data => {
          console.log(data);
          this.$socket.emit('syncFromDevice', data);
          window.location.href = "/";
        })
        .catch((error) => {
          console.error('Error:', error);
        });

      },

    },
    
  }

</script>
