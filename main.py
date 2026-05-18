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
TOTAL_LABS = 3

IR_BTN_1 = 12
IR_BTN_2 = 24
IR_BTN_3 = 94
IR_BTN_0_HOME = 22
IR_BTN_NEXT = 64
IR_BTN_PREV = 68

NAVIGATION_CODES = [IR_BTN_1, IR_BTN_2, IR_BTN_3, IR_BTN_0_HOME, IR_BTN_NEXT, IR_BTN_PREV]
DEBOUNCE_DELAY_MS = 200

active_system_mode = 0
pending_lab_command = None
last_navigation_time_ms = 0
rendered_system_mode = -1

oled_lock = asyncio.Lock()

def sync_read_ir_key():
    if IR_PIN.value() == 0:
        lead_low_duration = 0
        while IR_PIN.value() == 0 and lead_low_duration < 150:
            lead_low_duration += 1
            utime.sleep_us(100)
        
        lead_high_duration = 0
        while IR_PIN.value() == 1 and lead_high_duration < 60:
            lead_high_duration += 1
            utime.sleep_us(100)
        
        if lead_high_duration < 15:
            return None
        
        decoded_bytes = [0, 0, 0, 0]

        for bit_index in range(32):
            bit_low_duration = 0
            while IR_PIN.value() == 0 and bit_low_duration < 25:
                bit_low_duration += 1
                utime.sleep_us(100)
            
            bit_high_duration = 0
            while IR_PIN.value() == 1 and bit_high_duration < 45:
                bit_high_duration += 1
                utime.sleep_us(100)
            
            if bit_high_duration > 10:
                byte_index = bit_index // 8
                bit_position = bit_index % 8
                decoded_bytes[byte_index] |= 1 << bit_position
            
        address = decoded_bytes[0]
        inverted_address = decoded_bytes[1]
        command = decoded_bytes[2]

        if address + inverted_address == 0xFF:
            return command
        else:
            return None

    return None

async def controller_handler():
    global active_system_mode, pending_lab_command, last_navigation_time_ms
    while True:
        received_ir_code = sync_read_ir_key()

        if received_ir_code is not None:
            current_time_ms = utime.ticks_ms()
            
            if received_ir_code in NAVIGATION_CODES:
                if utime.ticks_diff(current_time_ms, last_navigation_time_ms) > DEBOUNCE_DELAY_MS:
                    last_navigation_time_ms = current_time_ms
                    
                    if received_ir_code == IR_BTN_1:
                        active_system_mode = 1
                    elif received_ir_code == IR_BTN_2:
                        active_system_mode = 2
                    elif received_ir_code == IR_BTN_3:
                        active_system_mode = 3
                    elif received_ir_code == IR_BTN_0_HOME:
                        active_system_mode = 0
                    elif received_ir_code == IR_BTN_NEXT:
                        active_system_mode = 1 if (active_system_mode >= TOTAL_LABS or active_system_mode == 0) else active_system_mode + 1
                    elif received_ir_code == IR_BTN_PREV:
                        active_system_mode = TOTAL_LABS if (active_system_mode <= 1) else active_system_mode - 1
                    
                    pending_lab_command = None 
            else:
                pending_lab_command = received_ir_code
        
        await asyncio.sleep_ms(5)

async def lab_1():
    global active_system_mode, rendered_system_mode
    while True:
        if active_system_mode == 1:
            if rendered_system_mode != 1: 
                async with oled_lock:
                    oled.fill(BLACK)
                    oled.text("lab1", 5, 20, WHITE)
                    oled.text("Press Next/Prev", 5, 60, WHITE)
                    oled.text("or 0 to Menu", 5, 80, WHITE)
                    oled.show()
                rendered_system_mode = 1
        await asyncio.sleep_ms(10)

async def lab_2():
    global active_system_mode, rendered_system_mode
    while True:
        if active_system_mode == 2:
            if rendered_system_mode != 2:
                async with oled_lock:
                    oled.fill(BLACK)
                    oled.text("lab2", 5, 20, WHITE)
                    oled.text("Press Next/Prev", 5, 60, WHITE)
                    oled.text("or 0 to Menu", 5, 80, WHITE)
                    oled.show()
                rendered_system_mode = 2
        await asyncio.sleep_ms(10)

async def lab_3():
    global active_system_mode, rendered_system_mode
    while True:
        if active_system_mode == 3:
            if rendered_system_mode != 3:
                async with oled_lock:
                    oled.fill(BLACK)
                    oled.text("lab3", 5, 20, WHITE)
                    oled.text("Press Next/Prev", 5, 60, WHITE)
                    oled.text("or 0 to Menu", 5, 80, WHITE)
                    oled.show()
                rendered_system_mode = 3
        await asyncio.sleep_ms(10)

async def main_menu():
    global active_system_mode, rendered_system_mode
    while True:
        if active_system_mode == 0:
            if rendered_system_mode != 0:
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
                
                rendered_system_mode = 0
        await asyncio.sleep_ms(10)

async def main():
    await asyncio.sleep_ms(200)
    await asyncio.gather(
        controller_handler(),
        main_menu(),
        lab_1(),
        lab_2(),
        lab_3()
    )

try:
    asyncio.run(main())
except KeyboardInterrupt:
    print("execution stopped by keyboard interrupt")