import socketio
import time
import random
import serial
import json
import os

from pk_system import allowed_command

s_io = socketio.Client()

# Open Serial
ser = serial.Serial(port='/dev/ttyAMA3', baudrate=38400)

# Try socket connection
def try_socket_connection(socket_io_client: socketio.Client):
    try:
        socket_io_client.connect(
            "http://localhost:5000")
    except Exception as e:
        print("Could no connect to SocketIO server at instanciation, retrying later, ", e)
    else:
        print("PKPY connected socket server with SID %s and transport %s" %
            (socket_io_client.sid, socket_io_client.transport))



##############
# Send message RS-485
##############
def sendSerial(message) :
    byte_to_send = bytes(message, 'utf-8')
    ser.write(byte_to_send)


##############
# Listen websocket and Send RS-485
##############
@s_io.on('/alarm')
def handle_alarm(data):
    ''' {["timeout"] : true/false}
    {["temp"] : 
        ["toHigh"] : true/false}
        ["toLow"] : true/false}
        ["diff"] : true/false}
    '''
    print("receive alarm %s" % data)
    
    alarmTempHigh = data['temp']['toHigh']
    alarmTempLow = data['temp']['toLow']
    alarmTempDiff = data['temp']['diff']

    if (alarmTempHigh) :
        print("send Alarm High")
        sendSerial('!alarmHigh 1\n')
    else :
        sendSerial('!alarmHigh 0\n')
    if (alarmTempLow) :
        print("send Alarm Low")
        sendSerial('!alarmLow 1\n')
    else :
        sendSerial('!alarmLow 0\n')
    if (alarmTempDiff) :
        print("send Alarm Diff")
        sendSerial('!alarmDiff 1\n')
    else :
        sendSerial('!alarmDiff 0\n')
    

@s_io.on('/timeout')
def handle_timeout(data):

    print("receive Timeout")
    sendSerial('!timeout\n')

@s_io.on('/getSettings')
def handle_getSettings(data):
    print("receive get settings")
    sendSerial('!getSettings\n')

@s_io.on('/getStatus')
def handle_getStatus(data):
    print("receive get status")
    sendSerial('!getStatus\n')

@s_io.on('/system')
def handle_system(data):
    print("receive system %s" % data)
    command = allowed_command(data)
    if command is None:
        print("system command refused")
        return
    os.system(command)


@s_io.on('/setSettings')
def handle_setSettings(data):
    #print("receive set Settings %s" % data)
    T1offset = data['T1offset']
    T2offset = data['T2offset']
    Tboiler = data['Tboiler']
    print("receive t1 offset %s" % T1offset, end = '')
    sendSerial('!T1offset:%s\n' % T1offset)
    print("receive t2 offset %s" % T2offset, end = '')
    sendSerial('!T2offset:%s\n' % T2offset)
    print("receive tboiler %s " % Tboiler)
    sendSerial('!Tboiler:%s\n' % Tboiler)

if __name__ == "__main__":
    print("start")
    
    try :
        ser.open()
    except :
        print("Serial port already open")

    # CONNECT websocket Client
    while not s_io.connected:
        print("CONNECT")
        try_socket_connection(s_io)
        time.sleep(0.5)

    while True :
        #listen Serial and send to socketserver
        try :
            line = ser.readline()
            line = line.decode("utf-8")
            line = line[:-1] # remove '\n' at the end
            if line.startswith('sensors') :
                T1 = line.split(':')[1]
                T2 = line.split(':')[2]
                s_io.emit('/sensors', {
                    'T1': T1,
                    'T2': T2
                })
            elif line.startswith('boiler') :
                boilerRcv = line.split(':')[1]
                boilerState = False
                if boilerRcv == "1" :
                    boilerState = True
                #print("EMIT : boiler:%s" % boilerState)
                s_io.emit('/boiler', {
                    'boiler': boilerState
                })
            elif line.startswith('door') :
                doorRcv = line.split(':')[1]
                doorState = False
                if doorRcv == "1" :
                    doorState = True
                #print("EMIT : door:%s" % doorState)
                s_io.emit('/door', {
                    'door': doorState
                })
            elif line.startswith('settings:') :
                data = json.loads(line[9:])
                T1offset = data['T1offset']
                T2offset = data['T2offset']
                Tboiler = data['Tboiler']
                print("EMIT /settings : T1offset : %s, T2offset :%s, Tboiler : %s" % (T1offset, T2offset, Tboiler))
                s_io.emit('/settings', {
                    'T1offset': T1offset,
                    'T2offset': T2offset,
                    'Tboiler' : Tboiler
                })
        except : 
            print("error receiving sensor")


            