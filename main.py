import uasyncio as asyncio
from machine import Pin, I2C
import utime
from OLED_1inch5 import OLED_1inch5

i2c = I2C(1, sda=Pin(6), scl=Pin(7), freq=400000)
oled = OLED_1inch5(0x3d, i2c)
IR_PIN = Pin(15, Pin.IN, Pin.PULL_UP)
led_green = Pin("LED", Pin.OUT)
led_red = Pin(10, Pin.OUT)

WHITE, BLACK = 15, 0
current_mode = 0  
TOTAL_LABS = 3    
last_command = None

old_mode = -1 
last_mode_switch = 0 

oled_lock = asyncio.Lock()

def sync_get_key():
    if IR_PIN.value() == 0:
        count = 0
        while IR_PIN.value() == 0 and count < 150:
            count += 1; utime.sleep_us(100)
        count = 0
        while IR_PIN.value() == 1 and count < 60:
            count += 1; utime.sleep_us(100)
        if count < 15:
            return None
        
        data = [0, 0, 0, 0]
        for i in range(32):
            bc = 0
            while IR_PIN.value() == 0 and bc < 25:
                bc += 1; utime.sleep_us(100)
            bc = 0
            while IR_PIN.value() == 1 and bc < 45:
                bc += 1; utime.sleep_us(100)
            if bc > 10:
                data[i // 8] |= 1 << (i % 8)
        return data[2] if data[0] + data[1] == 0xFF else None
    return None

async def input_handler():
    global current_mode, last_command, last_mode_switch
    while True:
        key = sync_get_key()
        if key is not None:
            now = utime.ticks_ms()
            
            if key in [12, 24, 94, 22, 64, 68]:
                if utime.ticks_diff(now, last_mode_switch) > 200:
                    last_mode_switch = now
                    
                    if key == 12:
                        current_mode = 1
                    elif key == 24:
                        current_mode = 2
                    elif key == 94:
                        current_mode = 3
                    elif key == 22:
                        current_mode = 0
                    elif key == 64:
                        current_mode = 1 if (current_mode >= TOTAL_LABS or current_mode == 0) else current_mode + 1
                    elif key == 68:
                        current_mode = TOTAL_LABS if (current_mode <= 1) else current_mode - 1
                    
                    last_command = None 
            else:
                last_command = key
        
        await asyncio.sleep_ms(5)

async def lab_1():
    global old_mode
    while True:
        if current_mode == 1:
            if old_mode != 1: 
                async with oled_lock:
                    oled.fill(BLACK)
                    oled.text("lab1", 5, 20, WHITE)
                    oled.text("Press Next/Prev", 5, 60, WHITE)
                    oled.text("or 0 to Menu", 5, 80, WHITE)
                    oled.show()
                old_mode = 1
        await asyncio.sleep_ms(10)

async def lab_2():
    global old_mode
    while True:
        if current_mode == 2:
            if old_mode != 2:
                async with oled_lock:
                    oled.fill(BLACK)
                    oled.text("lab2", 5, 20, WHITE)
                    oled.text("Press Next/Prev", 5, 60, WHITE)
                    oled.text("or 0 to Menu", 5, 80, WHITE)
                    oled.show()
                old_mode = 2
        await asyncio.sleep_ms(10)

async def lab_3():
    global old_mode
    while True:
        if current_mode == 3:
            if old_mode != 3:
                async with oled_lock:
                    oled.fill(BLACK)
                    oled.text("lab3", 5, 20, WHITE)
                    oled.text("Press Next/Prev", 5, 60, WHITE)
                    oled.text("or 0 to Menu", 5, 80, WHITE)
                    oled.show()
                old_mode = 3
        await asyncio.sleep_ms(10)

async def main_menu():
    global old_mode
    while True:
        if current_mode == 0:
            if old_mode != 0:
                led_green.off()
                led_red.off()
                async with oled_lock:
                    oled.fill(BLACK)
                    oled.text("MAIN MENU", 25, 10, WHITE)
                    oled.text("1) lab1", 10, 45, WHITE)
                    oled.text("2) lab2", 10, 65, WHITE)
                    oled.text("3) lab3", 10, 85, WHITE)
                    oled.text("press number", 5, 110, WHITE)
                    oled.show()
                old_mode = 0
        await asyncio.sleep_ms(10)

async def main():
    print("placeholder mode")
    await asyncio.sleep_ms(200)
    await asyncio.gather(
        input_handler(),
        main_menu(),
        lab_1(),
        lab_2(),
        lab_3()
    )

try:
    asyncio.run(main())
except KeyboardInterrupt:
    print("stopped by user interrupt")