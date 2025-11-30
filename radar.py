import serial
import pygame
import math
import sys
import time

# -----------------------------#
#   SERIAL PORT SETTINGS
# -----------------------------#
def connect_serial():
    ports = ['COM10', 'COM3', 'COM4', 'COM5', 'COM6']
    for port in ports:
        try:
            ser = serial.Serial(port, 9600, timeout=1)
            print(f"SUCCESS: Connected to {port}")
            return ser
        except:
            print(f"Failed to connect to {port}")
    
    print("Running in demo mode without hardware")
    return None

ser = connect_serial()

# -----------------------------#
#   RADAR SCREEN SETTINGS
# -----------------------------#
pygame.init()
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("ESP32 Radar Scanner - Military Edition")

clock = pygame.time.Clock()

CENTER = (WIDTH // 2, HEIGHT // 2)
RADIUS = min(WIDTH, HEIGHT) // 2 - 50

# Colors
DARK_GREEN = (0, 20, 0)
NEON_GREEN = (0, 255, 0)
BRIGHT_GREEN = (100, 255, 100)
CYAN = (0, 255, 255)
BLACK = (0, 0, 0)

# Store objects with fade information
objects = []
trails = []
current_color_mode = 'green'  # 'green' or 'cyan'

def get_color(alpha=255, color_mode=None):
    if color_mode is None:
        color_mode = current_color_mode
    
    if color_mode == 'cyan':
        return (0, min(255, alpha), min(255, alpha))
    else:
        return (0, min(255, alpha), 0)

def draw_radar_base():
    # Dark background
    screen.fill(BLACK)
    
    # Draw concentric circles
    for i in range(1, 6):
        radius = (RADIUS // 5) * i
        pygame.draw.circle(screen, get_color(100), CENTER, radius, 1)
        
        # Outer glow effect
        for glow in range(1, 4):
            glow_radius = radius + glow
            s = pygame.Surface((glow_radius*2, glow_radius*2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*get_color(30), 30), (glow_radius, glow_radius), glow_radius, 1)
            screen.blit(s, (CENTER[0]-glow_radius, CENTER[1]-glow_radius))
    
    # Draw angle markers
    for angle in range(0, 360, 30):
        rad = math.radians(angle)
        start_x = CENTER[0] + (RADIUS - 15) * math.cos(rad)
        start_y = CENTER[1] + (RADIUS - 15) * math.sin(rad)
        end_x = CENTER[0] + RADIUS * math.cos(rad)
        end_y = CENTER[1] + RADIUS * math.sin(rad)
        
        pygame.draw.line(screen, get_color(200), (start_x, start_y), (end_x, end_y), 2)
        
        # Draw angle labels for main directions
        if angle % 90 == 0:
            label_x = CENTER[0] + (RADIUS + 20) * math.cos(rad)
            label_y = CENTER[1] + (RADIUS + 20) * math.sin(rad)
            font = pygame.font.SysFont('courier', 16)
            text = font.render(f"{angle}°", True, get_color(255))
            text_rect = text.get_rect(center=(label_x, label_y))
            screen.blit(text, text_rect)
    
    # Draw distance labels
    for i in range(1, 5):
        distance = (200 // 4) * i
        y_pos = CENTER[1] - (RADIUS // 4) * i
        font = pygame.font.SysFont('courier', 14)
        text = font.render(f"{distance}cm", True, get_color(200))
        screen.blit(text, (CENTER[0] + 10, y_pos - 8))

def draw_sweeping_line(angle):
    rad = math.radians(angle)
    end_x = CENTER[0] + RADIUS * math.cos(rad)
    end_y = CENTER[1] + RADIUS * math.sin(rad)
    
    # Draw sweeping line with glow
    for i in range(3):
        glow_width = 3 - i
        alpha = 200 - i * 60
        s = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        color_with_alpha = get_color(alpha)
        pygame.draw.line(s, (*color_with_alpha, alpha), CENTER, (end_x, end_y), glow_width)
        screen.blit(s, (0, 0))
    
    # Main line
    pygame.draw.line(screen, get_color(255), CENTER, (end_x, end_y), 2)

def draw_objects(sweep_angle):
    global objects, trails
    
    # Update object opacities (fade out)
    objects = [obj for obj in objects if obj['opacity'] > 0.1]
    for obj in objects:
        obj['opacity'] *= 0.95  # Slow fade
    
    # Add trails for objects that are fading
    for obj in objects:
        if obj['opacity'] < 0.7:
            trails.append({
                'angle': obj['angle'],
                'distance': obj['distance'],
                'opacity': obj['opacity'] * 0.5,
                'age': 0
            })
    
    # Update and draw trails
    trails = [trail for trail in trails if trail['opacity'] > 0.05]
    for trail in trails:
        trail['opacity'] *= 0.98
        trail['age'] += 1
        
        rad = math.radians(trail['angle'])
        dist_px = (trail['distance'] / 200) * RADIUS
        dist_px = min(dist_px, RADIUS)
        
        obj_x = CENTER[0] + dist_px * math.cos(rad)
        obj_y = CENTER[1] + dist_px * math.sin(rad)
        
        # Draw trail dot
        alpha = int(trail['opacity'] * 255)
        s = pygame.Surface((20, 20), pygame.SRCALPHA)
        pygame.draw.circle(s, (*get_color(150), alpha), (10, 10), 3)
        screen.blit(s, (obj_x - 10, obj_y - 10))
    
    # Draw objects
    for obj in objects:
        rad = math.radians(obj['angle'])
        dist_px = (obj['distance'] / 200) * RADIUS
        dist_px = min(dist_px, RADIUS)
        
        obj_x = CENTER[0] + dist_px * math.cos(rad)
        obj_y = CENTER[1] + dist_px * math.sin(rad)
        
        # Draw object with glow
        alpha = int(obj['opacity'] * 255)
        
        # Glow effect
        for size, glow_alpha in [(15, 80), (10, 120), (5, 180)]:
            s = pygame.Surface((size*2, size*2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*get_color(255), glow_alpha), (size, size), size)
            screen.blit(s, (obj_x - size, obj_y - size))
        
        # Main dot
        pygame.draw.circle(screen, get_color(255), (int(obj_x), int(obj_y)), 6)
        
        # Draw distance label for bright objects
        if obj['opacity'] > 0.8:
            font = pygame.font.SysFont('courier', 12)
            text = font.render(f"{obj['distance']}cm", True, get_color(255))
            screen.blit(text, (obj_x + 8, obj_y + 8))
        
        # Ripple effect for new objects
        if obj.get('age', 0) < 10:
            ripple_size = 10 + obj.get('age', 0) * 2
            ripple_alpha = 100 - obj.get('age', 0) * 10
            s = pygame.Surface((ripple_size*2, ripple_size*2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*get_color(255), ripple_alpha), 
                             (ripple_size, ripple_size), ripple_size, 2)
            screen.blit(s, (obj_x - ripple_size, obj_y - ripple_size))
            obj['age'] = obj.get('age', 0) + 1

def draw_signal_bar():
    # Draw signal strength bar on the right
    bar_width = 30
    bar_height = 200
    bar_x = WIDTH - 50
    bar_y = HEIGHT // 2 - bar_height // 2
    
    # Bar background
    pygame.draw.rect(screen, BLACK, (bar_x, bar_y, bar_width, bar_height))
    pygame.draw.rect(screen, get_color(200), (bar_x, bar_y, bar_width, bar_height), 2)
    
    # Animated signal level
    level = 50 + int(50 * math.sin(pygame.time.get_ticks() * 0.01))
    level_height = (level / 100) * bar_height
    
    # Gradient fill
    for i in range(int(level_height)):
        color_value = int(255 * (i / level_height))
        y_pos = bar_y + bar_height - i
        color = get_color(color_value)
        pygame.draw.line(screen, color, (bar_x, y_pos), (bar_x + bar_width, y_pos), 1)

def draw_ui():
    # Draw UI information
    font = pygame.font.SysFont('courier', 14)
    
    # Color mode
    color_text = font.render(f"Color: {current_color_mode.upper()}", True, get_color(200))
    screen.blit(color_text, (10, 10))
    
    # Object count
    obj_text = font.render(f"Objects: {len(objects)}", True, get_color(200))
    screen.blit(obj_text, (10, 30))
    
    # Connection status
    status = "CONNECTED" if ser else "DEMO MODE"
    status_color = get_color(255) if ser else (255, 255, 0)
    status_text = font.render(f"Status: {status}", True, status_color)
    screen.blit(status_text, (10, 50))

def add_demo_objects():
    """Add some demo objects for testing"""
    global objects
    if len(objects) < 3 and pygame.time.get_ticks() % 2000 < 20:
        objects.append({
            'angle': pygame.time.get_ticks() % 360,
            'distance': 30 + (pygame.time.get_ticks() % 150),
            'opacity': 1.0
        })

# -----------------------------#
#         MAIN LOOP
# -----------------------------#
sweep_angle = 0
running = True

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False
            elif event.key == pygame.K_c:
                # Toggle color mode
                current_color_mode = 'cyan' if current_color_mode == 'green' else 'green'
                print(f"Color mode: {current_color_mode}")

    # Read serial data if available
    if ser:
        try:
            if ser.in_waiting > 0:
                data = ser.readline().decode().strip()
                if data and "," in data:
                    angle_str, dist_str = data.split(",")
                    angle = int(angle_str)
                    distance = float(dist_str)
                    
                    # Add new object
                    if 2 < distance < 200:
                        objects.append({
                            'angle': angle,
                            'distance': distance,
                            'opacity': 1.0
                        })
                        print(f"Object detected: {angle}°, {distance}cm")
        except Exception as e:
            print(f"Serial error: {e}")
    
    # Add demo objects if no hardware connected or for testing
    if not ser or pygame.time.get_ticks() % 5000 < 20:
        add_demo_objects()
    
    # Draw everything
    draw_radar_base()
    draw_sweeping_line(sweep_angle)
    draw_objects(sweep_angle)
    draw_signal_bar()
    draw_ui()
    
    # Update display
    pygame.display.flip()
    
    # Update sweep angle
    sweep_angle += 2
    if sweep_angle >= 360:
        sweep_angle = 0
    
    clock.tick(60)

pygame.quit()
if ser:
    ser.close()
sys.exit()