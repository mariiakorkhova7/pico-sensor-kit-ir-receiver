import uasyncio as asyncio
from machine import Pin, I2C, PWM, ADC
import utime
from OLED_1inch5 import OLED_1inch5

i2c = I2C(1, sda=Pin(6), scl=Pin(7), freq=400000)
oled = OLED_1inch5(0x3d, i2c)
IR_PIN = Pin(15, Pin.IN, Pin.PULL_UP)
led_green = Pin("LED", Pin.OUT)
led_red = Pin(10, Pin.OUT, value=1)

sound_sensor = ADC(Pin(28))

buzzer = PWM(Pin(12))
potentiometer = ADC(27)
button_blue = Pin(3, Pin.IN, Pin.PULL_UP)
photoresistor = ADC(Pin(26))

WHITE, BLACK = 15, 0
TOTAL_LABS = 3

IR_BTN_1 = 12
IR_BTN_2 = 24
IR_BTN_3 = 94
IR_BTN_0_HOME = 22
IR_BTN_NEXT = 64
IR_BTN_PREV = 68

MAZE_UP, MAZE_DOWN = 24, 82
MAZE_LEFT, MAZE_RIGHT = 8, 90

NAVIGATION_CODES = [IR_BTN_1, IR_BTN_2, IR_BTN_3, IR_BTN_0_HOME, IR_BTN_NEXT, IR_BTN_PREV]
DEBOUNCE_DELAY_MS = 200

active_system_mode = 0
pending_lab_command = None
last_navigation_time_ms = 0
rendered_system_mode = -1

oled_lock = asyncio.Lock()

def clamp(n, minn, maxn):
    return max(min(maxn, n), minn)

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
    
    GLOBAL_NAV = [IR_BTN_0_HOME, IR_BTN_NEXT, IR_BTN_PREV]
    MODE_SELECT = [IR_BTN_1, IR_BTN_2, IR_BTN_3]

    while True:
        received_ir_code = sync_read_ir_key()

        if received_ir_code is not None:
            current_time_ms = utime.ticks_ms()
            
            if received_ir_code in GLOBAL_NAV:
                if utime.ticks_diff(current_time_ms, last_navigation_time_ms) > DEBOUNCE_DELAY_MS:
                    last_navigation_time_ms = current_time_ms
                    
                    if received_ir_code == IR_BTN_0_HOME:
                        active_system_mode = 0
                    elif received_ir_code == IR_BTN_NEXT:
                        active_system_mode = 1 if (active_system_mode >= TOTAL_LABS or active_system_mode == 0) else active_system_mode + 1
                    elif received_ir_code == IR_BTN_PREV:
                        active_system_mode = TOTAL_LABS if (active_system_mode <= 1) else active_system_mode - 1
                    
                    pending_lab_command = None

            elif received_ir_code in MODE_SELECT:
                if active_system_mode == 0:
                    if utime.ticks_diff(current_time_ms, last_navigation_time_ms) > DEBOUNCE_DELAY_MS:
                        last_navigation_time_ms = current_time_ms
                        if received_ir_code == IR_BTN_1:
                            active_system_mode = 1
                        elif received_ir_code == IR_BTN_2:
                            active_system_mode = 2
                        elif received_ir_code == IR_BTN_3:
                            active_system_mode = 3
                        pending_lab_command = None
                else:
                    pending_lab_command = received_ir_code

            else:
                pending_lab_command = received_ir_code
        
        await asyncio.sleep_ms(5)

async def mode_1():
    global active_system_mode, rendered_system_mode, pending_lab_command
    
    melody = [659, 587, 370, 415, 554, 494, 294, 330, 494, 440, 277, 330, 440]
    durations = [8, 8, 4, 4, 8, 8, 4, 4, 8, 8, 4, 4, 2]
    
    is_playing = False
    note_index = 0
    last_btn_state = 1
    last_btn_press_time = 0

    while True:
        if active_system_mode == 1:
            if rendered_system_mode != 1: 
                async with oled_lock:
                    oled.fill(BLACK)
                    oled.text("mode 1: BUZZER", 5, 10, WHITE)
                    oled.text("play music:", 5, 40, WHITE)
                    oled.text("press blue btn", 5, 60, WHITE)
                    oled.text("control volume:", 5, 90, WHITE)
                    oled.text("use pot", 5, 110, WHITE)
                    oled.show()
                rendered_system_mode = 1
                buzzer.duty_u16(0)

            current_time = utime.ticks_ms()
            btn_state = button_blue.value()

            if btn_state == 0 and last_btn_state == 1:
                if utime.ticks_diff(current_time, last_btn_press_time) > 50:
                    is_playing = not is_playing
                    last_btn_press_time = current_time
            last_btn_state = btn_state

            if is_playing:
                vol = potentiometer.read_u16() // 2
                note_duration = 1000 // durations[note_index]

                buzzer.freq(melody[note_index])
                buzzer.duty_u16(vol)
                
                await asyncio.sleep_ms(note_duration)
                buzzer.duty_u16(0)
                await asyncio.sleep_ms(50)

                note_index += 1

                if note_index >= len(melody):
                    note_index = 0
            else:
                buzzer.duty_u16(0)
                await asyncio.sleep_ms(10)
        else:
            buzzer.duty_u16(0)
            is_playing = False
            note_index = 0
            await asyncio.sleep_ms(10)

async def mode_2():
    global active_system_mode, rendered_system_mode, pending_lab_command
    
    is_measuring = True
    last_btn_state = 1
    last_btn_press_time = 0
    
    while True:
        if active_system_mode == 2:
            current_time = utime.ticks_ms()
            btn_state = button_blue.value()

            if btn_state == 0 and last_btn_state == 1:
                if utime.ticks_diff(current_time, last_btn_press_time) > 50:
                    is_measuring = not is_measuring
                    last_btn_press_time = current_time
                    rendered_system_mode = -1 
            last_btn_state = btn_state

            if pending_lab_command is not None:
                is_measuring = not is_measuring
                pending_lab_command = None
                rendered_system_mode = -1

            if is_measuring:
                photo_val = photoresistor.read_u16()
                pot_val = potentiometer.read_u16()
                
                brightness = (photo_val / 65535) * 100
                pot_percent = (pot_val / 65535) * 100
                
                if brightness < pot_percent:
                    led_red.value(0)
                else:
                    led_red.value(1)
                
                width_bar = int(brightness * 1.25)
                if width_bar < 1:
                    width_bar = 1
                
                async with oled_lock:
                    oled.fill(BLACK)
                    oled.text("mode 2: LIGHT", 5, 10, WHITE)
                    oled.text(f"light: {brightness:.1f}%", 5, 30, WHITE)
                    oled.text(f"limit: {pot_percent:.1f}%", 5, 45, WHITE)
                    
                    oled.rect(0, 60, 127, 30, WHITE)
                    oled.fill_rect(1, 61, width_bar, 28, WHITE)
                    oled.show()
                
                rendered_system_mode = 2
                for _ in range(25):
                    if active_system_mode != 2 or pending_lab_command is not None:
                        break
                    await asyncio.sleep_ms(20) 
            else:
                led_red.value(1)
                if rendered_system_mode != 200: 
                    async with oled_lock:
                        oled.fill(BLACK)
                        oled.text("mode 2: LIGHT", 5, 5, WHITE)
                        oled.text("PAUSED", 40, 40, WHITE)
                        oled.text("press blue btn", 10, 60, WHITE)
                        oled.show()
                    rendered_system_mode = 200
                await asyncio.sleep_ms(50)
        else:
            led_red.value(1)
            is_measuring = True
            await asyncio.sleep_ms(10)

async def mode_3():
    global active_system_mode, rendered_system_mode, pending_lab_command
    
    BLOCK_SIZE = 7
    PLAYER_SIZE = 3
    Y_OFFSET = 15
    
    layout = [
        [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
        [1,0,0,0,1,0,0,0,0,0,0,0,0,0,0,1],
        [1,0,1,0,1,0,1,1,1,1,1,1,1,1,0,1],
        [1,0,1,0,0,0,0,0,0,0,0,0,0,1,0,1],
        [1,0,1,1,1,1,1,1,1,1,1,1,0,1,0,1],
        [1,0,0,0,0,0,0,0,0,0,0,1,0,1,0,1],
        [1,1,1,1,1,1,1,1,1,1,0,1,0,1,0,1],
        [1,0,0,0,0,0,0,0,0,1,0,0,0,1,0,1],
        [1,0,1,1,1,1,1,1,0,1,1,1,1,1,0,1],
        [1,0,1,0,0,0,0,1,0,0,0,0,0,0,0,1],
        [1,0,1,0,1,1,0,1,1,1,1,1,1,1,1,1],
        [1,0,0,0,1,0,0,0,0,0,0,0,0,0,0,1],
        [1,1,1,1,1,0,1,1,1,1,1,1,1,1,0,1],
        [1,0,0,0,0,0,1,0,0,0,0,0,0,0,0,1],
        [1,0,1,1,1,1,1,0,1,1,1,1,1,1,2,1],
        [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    ]
    
    px, py = 1, 1 
    force_redraw = True

    while True:
        if active_system_mode == 3:
            if pending_lab_command is not None:
                new_x, new_y = px, py
                if pending_lab_command == MAZE_UP:
                    new_y -= 1
                elif pending_lab_command == MAZE_DOWN:
                    new_y += 1
                elif pending_lab_command == MAZE_LEFT:
                    new_x -= 1
                elif pending_lab_command == MAZE_RIGHT:
                    new_x += 1
                
                if layout[new_y][new_x] != 1:
                    px, py = new_x, new_y
                    force_redraw = True
                pending_lab_command = None

            if force_redraw or rendered_system_mode != 3:
                async with oled_lock:
                    oled.fill(BLACK)
                    oled.text("mode 3: MAZE", 15, 2, WHITE)
                    
                    for r in range(16):
                        for c in range(16):
                            cell = layout[r][c]
                            x_pos = c * BLOCK_SIZE + 8
                            y_pos = r * BLOCK_SIZE + Y_OFFSET
                            
                            if cell == 1:
                                oled.fill_rect(x_pos, y_pos, BLOCK_SIZE, BLOCK_SIZE, WHITE)
                            elif cell == 2:
                                oled.line(x_pos, y_pos, x_pos+BLOCK_SIZE, y_pos+BLOCK_SIZE, WHITE)
                                oled.line(x_pos+BLOCK_SIZE, y_pos, x_pos, y_pos+BLOCK_SIZE, WHITE)
                    
                    draw_x = px * BLOCK_SIZE + 8 + 2
                    draw_y = py * BLOCK_SIZE + Y_OFFSET + 2
                    oled.rect(draw_x, draw_y, PLAYER_SIZE, PLAYER_SIZE, WHITE)
                    oled.show()
                
                rendered_system_mode = 3
                force_redraw = False
                
                if layout[py][px] == 2:
                    async with oled_lock:
                        oled.fill(BLACK)
                        oled.text("COMPLETE!", 35, 60, WHITE)
                        oled.show()
                    await asyncio.sleep(2)
                    px, py = 1, 1
                    force_redraw = True

            await asyncio.sleep_ms(20)
        else:
            px, py = 1, 1 
            force_redraw = True
            await asyncio.sleep_ms(100)

async def main_menu():
    global active_system_mode, rendered_system_mode
    while True:
        if active_system_mode == 0:
            if rendered_system_mode != 0:
                led_green.off()
                led_red.value(1)
                async with oled_lock:
                    oled.fill(BLACK)
                    oled.text("0) MAIN MENU", 10, 10, WHITE)
                    oled.text("1) mode 1", 10, 40, WHITE)
                    oled.text("2) mode 2", 10, 60, WHITE)
                    oled.text("3) mode 3", 10, 80, WHITE)
                    oled.text("press number _", 5, 110, WHITE)
                    oled.show()
                
                rendered_system_mode = 0
        await asyncio.sleep_ms(10)

async def main():
    await asyncio.sleep_ms(200)
    await asyncio.gather(
        controller_handler(),
        main_menu(),
        mode_1(),
        mode_2(),
        mode_3()
    )

try:
    asyncio.run(main())
except KeyboardInterrupt:
    print("execution stopped by keyboard interrupt")