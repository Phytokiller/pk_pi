import socketio
import eventlet
import time
import os

from pk_system import Gate



print (socketio.__version__)
sio = socketio.Server(cors_allowed_origins=[])

app = socketio.WSGIApp(sio, static_files={
    '/': {'content_type': 'text/html', 'filename': 'index.html'}
})

port = 5000

# Le port est ouvert sur le réseau : les ordres sont réservés à la station.
gate = Gate()

@sio.event
def connect(sid, environ):
    print('connect ', sid)
    gate.connect(sid, environ)
@sio.event
def disconnect(sid):
    print('disconnect ', sid)
    gate.disconnect(sid)


"""
###############################################
#
#    FROM MANAGER (WEB)
#
################################################
"""
@sio.on('syncFromManager')
def handle_processing(sid, data):
    # Return elapsed_time and palettes object while bath is processing
    print("Syncing data from manager %s" % data)
    sio.emit('/syncFromManager', data, broadcast=True, include_self=False)

"""
###############################################
#
#    FROM SCREEN (PI)
#
################################################
"""
@sio.on('syncFromDevice')
@gate.local_only
def handle_processing(sid, data):
    # Return elapsed_time and palettes object while bath is processing
    print("Syncing data from device %s" % data)
    sio.emit('/syncFromDevice', data, broadcast=True, include_self=False)

@sio.on('processing')
@gate.local_only
def handle_processing(sid, data):
    # Return elapsed_time and palettes object while bath is processing
    print("Bath processing data %s" % data)
    sio.emit('/processing', data, broadcast=True, include_self=False)

@sio.on('start')
@gate.local_only
def handle_processing(sid, data):
    # Return true each time a bath is starting
    print("Bath started %s" % data)
    sio.emit('/start', data, broadcast=True, include_self=False)
    os.system('omxplayer ~/pk_pi/sound/python_sounds_start.mp3 &')

@sio.on('stop')
@gate.local_only
def handle_processing(sid, data):
    # Return true each time a bath was done
    print("Bath stopped %s" % data)
    sio.emit('/stop', data, broadcast=True, include_self=False)
    os.system('omxplayer ~/pk_pi/sound/python_sounds_done.mp3 &')

@sio.on('alarm')
@gate.local_only
def handle_processing(sid, data):
    # Return true if an error has been detected while processing bath
    print("Alarm %s" % data)
    sio.emit('/alarm', data, broadcast=True, include_self=False)
    #if (data['temp']) :
    #    os.system('omxplayer ~/pk_pi/sound/python_sounds_end_timer.mp3')
    #if (data['timeout']) :
    #    os.system('omxplayer ~/pk_pi/sound/python_sounds_end_timer.mp3')

@sio.on('timeout')
@gate.local_only
def handle_processing(sid, data):
    # Return true if an error has been detected while processing bath
    print("Timeout %s" % data)
    sio.emit('/timeout', data, broadcast=True, include_self=False)

@sio.on('getSettings')
@gate.local_only
def handle_processing(sid, data):
    print("getSettings %s" % data)
    sio.emit('/getSettings', data, broadcast=True, include_self=False)

@sio.on('setSettings')
@gate.local_only
def handle_processing(sid, data):
    print("setSettings %s" % data)
    sio.emit('/setSettings', data, broadcast=True, include_self=False)

@sio.on('getStatus')
@gate.local_only
def handle_processing(sid, data):
    print("getStatus %s" % data)
    sio.emit('/getStatus', data, broadcast=True, include_self=False)

@sio.on('system')
#{"cmd" : 'reboot'}
@gate.local_only
def handle_processing(sid, data):
    print("system %s" % data)
    sio.emit('/system', data, broadcast=True, include_self=False)

"""
###############################################
#
#    FROM ARDUINO
#
################################################
"""
@sio.on('/sensors')
@gate.local_only
def handle_sensor(sid, data):
    print("receive sensors %s" % data)
    sio.emit('sensors', data) 


@sio.on('/boiler')
@gate.local_only
def handle_boiler(sid, data):
    print("receive boiler %s " % data)
    sio.emit('boiler', data) 


@sio.on('/door')
@gate.local_only
def handle_door(sid, data):
    print("receive door %s " % data)
    sio.emit('door', data) 

@sio.on('/settings')
@gate.local_only
def handle_settings(sid, data):
    print("receive settings %s " % data)
    sio.emit('settings', data) 




if __name__ == '__main__':
    eventlet.wsgi.server(eventlet.listen(('', port)), app)
    while True :
        time.sleep(1)
