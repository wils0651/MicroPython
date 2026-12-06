from machine import Pin, PWM
import time

MAX_SPEED = 255  # Speed value for the car
FREQUENCY = 1000  # Frequency for the PWM signals

TIME_DURATION = 300  # Duration for the car to run

R_B = PWM(Pin(11))
R_A = PWM(Pin(10))
L_B = PWM(Pin(13))
L_A = PWM(Pin(12))

class tim_car:
    def __init__(self):
        R_B.freq(FREQUENCY)
        R_A.freq(FREQUENCY)
        L_B.freq(FREQUENCY)
        L_A.freq(FREQUENCY)

    def forward(self):
        self.ramp_speed(TIME_DURATION, 'run')

    def backward(self):
        self.ramp_speed(TIME_DURATION, 'back')

    def left(self):
        self.ramp_speed(180, 'left')

    def right(self):
        self.ramp_speed(180, 'right')
        
    def stop(self):
        self.Car_Stop()


    def ramp_speed(self, run_time, type, increment_time=0.004):
        # ramp speed up to half of time
        half_time = run_time / 2
        speed = 0
        time_increments_at_max_speed = 0

        # gradually increase speed until half of the time is reached
        for time_increment in range(0, half_time, 1):
            speed = speed + 1
            if speed > MAX_SPEED:
                speed = MAX_SPEED
                time_increments_at_max_speed += 1
            self.Car_Go(speed, speed, type)
            time.sleep(increment_time)

        for time_increment in range(0, half_time, 1):
            if time_increments_at_max_speed > 0:
                time_increments_at_max_speed -= 1
            else:
                speed = speed - 1
                if speed < 0:
                    self.Car_Stop()
                    return
                
                self.Car_Go(speed, speed, type)
            time.sleep(increment_time)

    def Car_Go(self, speed1, speed2, type):
        if type == 'run':
            self.Car_Run(speed1, speed2)
        elif type == 'back':
            self.Car_Back(speed1, speed2)
        elif type == 'left':
            self.Car_Left(speed1, speed2)
        elif type == 'right':
            self.Car_Right(speed1, speed2)
        else:
            print("Invalid type. Use 'run', 'back', 'left', or 'right'.")

    def Car_Run(self, speed1, speed2):
        speed1 = speed1*257
        speed2 = speed2*257
        R_B.duty_u16(0)
        R_A.duty_u16(speed2)
        L_B.duty_u16(speed1)
        L_A.duty_u16(0)

    def Car_Stop(self):
        R_B.duty_u16(0)
        R_A.duty_u16(0)
        L_B.duty_u16(0)
        L_A.duty_u16(0)
    
    def Car_Back(self, speed1, speed2):
        speed1 = speed1*257
        speed2 = speed2*257
        R_B.duty_u16(speed2)
        R_A.duty_u16(0)
        L_B.duty_u16(0)
        L_A.duty_u16(speed1)
        
    def Car_Left(self, speed1, speed2):
        speed1 = speed1*257
        speed2 = speed2*257
        R_B.duty_u16(0)
        R_A.duty_u16(speed2)
        L_B.duty_u16(0)
        L_A.duty_u16(speed1)
        
    def Car_Right(self, speed1, speed2):
        speed1 = speed1*257
        speed2 = speed2*257
        R_B.duty_u16(speed2)
        R_A.duty_u16(0)
        L_B.duty_u16(speed1)
        L_A.duty_u16(0)
        
        