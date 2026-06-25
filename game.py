import pygame
import random
import math
import sys

# ============================================================================
# NUMPY AVAILABILITY CHECK
# ============================================================================
try:
    import numpy as np
    NUMPY_AVAILABLE = True
    print("✅ NumPy found - Professional sound generation enabled")
except ImportError:
    NUMPY_AVAILABLE = False
    print("⚠️ NumPy not found - Basic sound generation active")
    print("   For best audio quality, install: pip install numpy")

# ============================================================================
# PYGAME INITIALIZATION
# ============================================================================
pygame.init()
pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=1024)

# ============================================================================
# GAME CONSTANTS
# ============================================================================
WIDTH, HEIGHT = 800, 600
FPS = 60

# Color palette (RGB tuples)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
CYAN = (0, 217, 255)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
YELLOW = (255, 255, 0)
PURPLE = (255, 0, 255)
ORANGE = (255, 170, 0)
PINK = (255, 105, 180)

# ============================================================================
# LEVEL CONFIGURATION
# ============================================================================
LEVEL_CONFIG = {
    1: {'enemy_speed': 2, 'spawn_rate': 80, 'enemy_health': 1, 'target_score': 500, 'bg': (10, 10, 46)},
    2: {'enemy_speed': 2.5, 'spawn_rate': 70, 'enemy_health': 2, 'target_score': 1000, 'bg': (26, 10, 62)},
    3: {'enemy_speed': 3, 'spawn_rate': 60, 'enemy_health': 2, 'target_score': 1500, 'bg': (42, 10, 30)},
    4: {'enemy_speed': 3.5, 'spawn_rate': 50, 'enemy_health': 3, 'target_score': 2000, 'bg': (10, 42, 46)},
    5: {'enemy_speed': 4, 'spawn_rate': 40, 'enemy_health': 4, 'target_score': 3000, 'bg': (42, 26, 14)}
}

# ============================================================================
# ADVANCED SOUND GENERATION UTILITIES
# ============================================================================
class SoundGenerator:
    def __init__(self, sample_rate=44100):
        self.sample_rate = sample_rate
        self.numpy_available = NUMPY_AVAILABLE
        print("🎵 Professional Sound Generator initialized")

    def apply_adsr_envelope(self, samples, attack=0.01, decay=0.05, sustain_level=0.7, release=0.1, duration=1.0):
        if not self.numpy_available:
            return samples
        
        num_samples = len(samples)
        envelope = np.ones(num_samples)
        
        attack_samples = int(attack * self.sample_rate)
        decay_samples = int(decay * self.sample_rate)
        release_samples = int(release * self.sample_rate)
        sustain_samples = num_samples - attack_samples - decay_samples - release_samples
        
        if attack_samples > 0:
            envelope[:attack_samples] = np.linspace(0, 1, attack_samples)
        
        if decay_samples > 0:
            start_idx = attack_samples
            end_idx = attack_samples + decay_samples
            envelope[start_idx:end_idx] = np.linspace(1, sustain_level, decay_samples)
        
        if sustain_samples > 0:
            start_idx = attack_samples + decay_samples
            end_idx = start_idx + sustain_samples
            envelope[start_idx:end_idx] = sustain_level
        
        if release_samples > 0:
            start_idx = num_samples - release_samples
            envelope[start_idx:] = np.linspace(sustain_level, 0, release_samples)
        
        return samples * envelope

    def add_harmonics(self, frequency, duration, harmonics_data):
        if not NUMPY_AVAILABLE:
            samples = int(self.sample_rate * duration)
            wave = []
            for i in range(samples):
                t = i / self.sample_rate
                sample = math.sin(2 * math.pi * frequency * t)
                wave.append(sample)
            return wave
        
        num_samples = int(self.sample_rate * duration)
        t = np.linspace(0, duration, num_samples, False)
        combined_wave = np.zeros(num_samples)
        
        for harmonic_num, amplitude in harmonics_data:
            harmonic_freq = frequency * harmonic_num
            harmonic_wave = amplitude * np.sin(2 * np.pi * harmonic_freq * t)
            combined_wave += harmonic_wave
        
        max_amplitude = np.max(np.abs(combined_wave))
        if max_amplitude > 0:
            combined_wave = combined_wave / max_amplitude
        
        return combined_wave

    def create_stereo_sound(self, left_channel, right_channel=None, master_volume=0.5):
        if right_channel is None:
            right_channel = left_channel
        
        if NUMPY_AVAILABLE:
            left = np.array(left_channel) if not isinstance(left_channel, np.ndarray) else left_channel
            right = np.array(right_channel) if not isinstance(right_channel, np.ndarray) else right_channel
            
            min_length = min(len(left), len(right))
            left = left[:min_length]
            right = right[:min_length]
            
            stereo_array = np.zeros((min_length, 2), dtype=np.int16)
            stereo_array[:, 0] = (left * master_volume * 32767).astype(np.int16)
            stereo_array[:, 1] = (right * master_volume * 32767).astype(np.int16)
            
            return pygame.sndarray.make_sound(stereo_array)
        else:
            min_length = min(len(left_channel), len(right_channel))
            stereo_data = []
            for i in range(min_length):
                left_sample = int(left_channel[i] * master_volume * 32767)
                right_sample = int(right_channel[i] * master_volume * 32767)
                stereo_data.append([left_sample, right_sample])
            return pygame.sndarray.make_sound(stereo_data)

# ============================================================================
# MAIN GAME CLASS
# ============================================================================
class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("SPACE SHOOTER - Cosmic Battle")
        self.clock = pygame.time.Clock()
        
        self.font_large = pygame.font.Font(None, 72)
        self.font_medium = pygame.font.Font(None, 48)
        self.font_small = pygame.font.Font(None, 32)
        self.font_tiny = pygame.font.Font(None, 24)
        
        self.state = 'menu'
        self.current_level = 1
        self.score = 0
        self.lives = 3
        self.unlocked_levels = [1]
        self.high_scores = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
        self.sound_enabled = True
        self.level_complete = False
        
        self.menu_scroll = 0
        self.manual_scroll = 0
        self.shake_amount = 0
        self.shake_duration = 0
        self.screen_glass_shards = []
        
        self.heart_states = [{'broken': False, 'crack_lines': []} for _ in range(5)]
        self.ship_damage_level = 0
        
        self.stars = self.create_stars()
        
        self.sound_generator = SoundGenerator(sample_rate=44100)
        self.music_channel = None
        self.current_music = None
        self.init_sounds()
        
        self.last_click_time = 0
        self.click_cooldown = 300
        
        self.reset_game()
        print("🎮 Game initialized successfully!")

    def init_sounds(self):
        try:
            print("🔊 Initializing professional sound system...")
            
            self.shoot_sound = self.generate_laser_sound()
            print("  ✓ Laser sound generated")
            
            self.explosion_sound = self.generate_explosion_sound()
            print("  ✓ Explosion sound generated")
            
            self.glass_break_sound = self.generate_glass_shatter_sound()
            print("  ✓ Glass shatter sound generated")
            
            self.powerup_sound = self.generate_powerup_sound()
            print("  ✓ Power-up sound generated")
            
            self.thriller_music = self.generate_intense_music()
            print("  ✓ Intense battle music generated")
            
            self.sad_music = self.generate_melancholy_music()
            print("  ✓ Game over music generated")
            
            self.victory_music = self.generate_victory_fanfare()
            print("  ✓ Victory music generated")
            
            pygame.mixer.set_num_channels(8)
            self.music_channel = pygame.mixer.Channel(0)
            self.music_channel.set_volume(0.6)
            
            print("✅ Sound system ready!\n")
        except Exception as e:
            print(f"❌ Sound initialization error: {e}")
            self.sound_enabled = False

    def generate_laser_sound(self):
        duration = 0.12
        num_samples = int(self.sound_generator.sample_rate * duration)
        
        if NUMPY_AVAILABLE:
            t = np.linspace(0, duration, num_samples, False)
            frequency = 1200 - (t / duration) * 800
            wave = np.sin(2 * np.pi * frequency * t)
            wave += 0.5 * np.sin(2 * np.pi * frequency * 2 * t)
            wave += 0.25 * np.sin(2 * np.pi * frequency * 3 * t)
            envelope = np.exp(-t * 15)
            wave = wave * envelope
            wave = wave / np.max(np.abs(wave))
            left_channel = wave
            right_channel = wave * 0.95
            return self.sound_generator.create_stereo_sound(left_channel, right_channel, 0.4)
        else:
            wave = []
            for i in range(num_samples):
                t = i / self.sound_generator.sample_rate
                freq = 1200 - (t / duration) * 800
                amplitude = math.exp(-t * 15)
                sample = math.sin(2 * math.pi * freq * t) * amplitude
                wave.append([int(sample * 32767 * 0.4), int(sample * 32767 * 0.4)])
            return pygame.sndarray.make_sound(wave)

    def generate_explosion_sound(self):
        duration = 0.4
        num_samples = int(self.sound_generator.sample_rate * duration)
        
        if NUMPY_AVAILABLE:
            t = np.linspace(0, duration, num_samples, False)
            rumble1 = np.sin(2 * np.pi * 50 * t) * 0.4
            rumble2 = np.sin(2 * np.pi * 80 * t) * 0.3
            noise = np.random.uniform(-1, 1, num_samples) * 0.35
            crunch = np.sin(2 * np.pi * 200 * t) * 0.2
            wave = rumble1 + rumble2 + noise + crunch
            envelope = np.exp(-t * 7)
            wave = wave * envelope
            wave = wave / np.max(np.abs(wave))
            return self.sound_generator.create_stereo_sound(wave, wave, 0.5)
        else:
            wave = []
            for i in range(num_samples):
                t = i / self.sound_generator.sample_rate
                rumble = math.sin(2 * math.pi * 60 * t) * 0.4
                noise = random.uniform(-1, 1) * 0.35
                envelope = math.exp(-t * 7)
                sample = (rumble + noise) * envelope
                wave.append([int(sample * 32767 * 0.5), int(sample * 32767 * 0.5)])
            return pygame.sndarray.make_sound(wave)

    def generate_glass_shatter_sound(self):
        duration = 0.45
        num_samples = int(self.sound_generator.sample_rate * duration)
        
        if NUMPY_AVAILABLE:
            t = np.linspace(0, duration, num_samples, False)
            glass1 = np.sin(2 * np.pi * 2400 * t) * 0.25
            glass2 = np.sin(2 * np.pi * 3200 * t) * 0.20
            glass3 = np.sin(2 * np.pi * 4100 * t) * 0.15
            noise = np.random.uniform(-1, 1, num_samples) * 0.35
            crack = np.sin(2 * np.pi * 850 * t) * 0.25
            wave = glass1 + glass2 + glass3 + noise + crack
            envelope = np.exp(-t * 5.5)
            wave = wave * envelope
            wave = wave / np.max(np.abs(wave))
            return self.sound_generator.create_stereo_sound(wave, wave, 0.55)
        else:
            wave = []
            for i in range(num_samples):
                t = i / self.sound_generator.sample_rate
                high1 = math.sin(2 * math.pi * 2400 * t) * 0.25
                high2 = math.sin(2 * math.pi * 3200 * t) * 0.20
                noise = random.uniform(-1, 1) * 0.35
                envelope = math.exp(-t * 5.5)
                sample = (high1 + high2 + noise) * envelope
                wave.append([int(sample * 32767 * 0.55), int(sample * 32767 * 0.55)])
            return pygame.sndarray.make_sound(wave)

    def generate_powerup_sound(self):
        duration = 0.22
        num_samples = int(self.sound_generator.sample_rate * duration)
        
        if NUMPY_AVAILABLE:
            t = np.linspace(0, duration, num_samples, False)
            frequency = 600 + (t / duration) * 1400
            wave = np.sin(2 * np.pi * frequency * t)
            wave += 0.4 * np.sin(2 * np.pi * frequency * 2 * t)
            wave += 0.2 * np.sin(2 * np.pi * frequency * 3 * t)
            envelope = np.exp(-t * 6)
            wave = wave * envelope
            wave = wave / np.max(np.abs(wave))
            return self.sound_generator.create_stereo_sound(wave, wave, 0.4)
        else:
            wave = []
            for i in range(num_samples):
                t = i / self.sound_generator.sample_rate
                freq = 600 + (t / duration) * 1400
                envelope = math.exp(-t * 6)
                sample = math.sin(2 * math.pi * freq * t) * envelope
                wave.append([int(sample * 32767 * 0.4), int(sample * 32767 * 0.4)])
            return pygame.sndarray.make_sound(wave)

    def generate_intense_music(self):
        duration = 8.0
        num_samples = int(self.sound_generator.sample_rate * duration)
        
        if NUMPY_AVAILABLE:
            t = np.linspace(0, duration, num_samples, False)
            bass = np.sin(2 * np.pi * 55 * t) * 0.28
            sub_bass = np.sin(2 * np.pi * 27.5 * t) * 0.15
            pulse = np.sin(2 * np.pi * 2 * t) * 0.18
            bass = bass * (1 + pulse)
            strings = np.sin(2 * np.pi * 220 * t) * 0.14 * np.abs(np.sin(t * 1.5))
            high = np.sin(2 * np.pi * 880 * t) * 0.10 * np.abs(np.sin(t * 3))
            tension = np.sin(2 * np.pi * 117 * t) * 0.08 * np.abs(np.sin(t * 4))
            music = bass + sub_bass + strings + high + tension
            fade_samples = int(0.1 * self.sound_generator.sample_rate)
            fade_in = np.linspace(0, 1, fade_samples)
            fade_out = np.linspace(1, 0, fade_samples)
            music[:fade_samples] *= fade_in
            music[-fade_samples:] *= fade_out
            music = music / np.max(np.abs(music))
            return self.sound_generator.create_stereo_sound(music, music, 0.35)
        else:
            wave = []
            for i in range(num_samples):
                t = i / self.sound_generator.sample_rate
                bass = math.sin(2 * math.pi * 55 * t) * 0.28
                pulse = math.sin(2 * math.pi * 2 * t) * 0.18
                strings = math.sin(2 * math.pi * 220 * t) * 0.14
                combined = (bass * (1 + pulse) + strings)
                wave.append([int(combined * 32767 * 0.35), int(combined * 32767 * 0.35)])
            return pygame.sndarray.make_sound(wave)

    def generate_melancholy_music(self):
        duration = 6.0
        num_samples = int(self.sound_generator.sample_rate * duration)
        
        if NUMPY_AVAILABLE:
            t = np.linspace(0, duration, num_samples, False)
            note1 = np.sin(2 * np.pi * 440 * t) * 0.22 * np.exp(-t * 0.5)
            note2 = np.sin(2 * np.pi * 329.6 * t) * 0.18
            note3 = np.sin(2 * np.pi * 220 * t) * 0.15
            minor_third = np.sin(2 * np.pi * 261.6 * t) * 0.12
            bass = np.sin(2 * np.pi * 110 * t) * 0.13
            music = note1 + note2 + note3 + minor_third + bass
            fade_samples = int(0.2 * self.sound_generator.sample_rate)
            fade_in = np.linspace(0, 1, fade_samples)
            fade_out = np.linspace(1, 0, fade_samples)
            music[:fade_samples] *= fade_in
            music[-fade_samples:] *= fade_out
            music = music / np.max(np.abs(music))
            return self.sound_generator.create_stereo_sound(music, music, 0.4)
        else:
            wave = []
            for i in range(num_samples):
                t = i / self.sound_generator.sample_rate
                note1 = math.sin(2 * math.pi * 440 * t) * 0.22 * math.exp(-t * 0.5)
                note2 = math.sin(2 * math.pi * 329.6 * t) * 0.18
                bass = math.sin(2 * math.pi * 110 * t) * 0.13
                combined = note1 + note2 + bass
                wave.append([int(combined * 32767 * 0.4), int(combined * 32767 * 0.4)])
            return pygame.sndarray.make_sound(wave)

    def generate_victory_fanfare(self):
        duration = 5.0
        num_samples = int(self.sound_generator.sample_rate * duration)
        
        if NUMPY_AVAILABLE:
            t = np.linspace(0, duration, num_samples, False)
            note_c = np.sin(2 * np.pi * 523 * t) * 0.22
            note_e = np.sin(2 * np.pi * 659 * t) * 0.18 * np.abs(np.sin(t * 2))
            note_g = np.sin(2 * np.pi * 784 * t) * 0.15 * np.abs(np.sin(t * 3))
            arpeggio = np.sin(2 * np.pi * 1047 * t) * 0.12 * np.abs(np.sin(t * 5))
            kick_pattern = np.abs(np.sin(t * 4 * math.pi)) > 0.85
            kick = np.sin(2 * np.pi * 80 * t) * 0.30 * kick_pattern
            music = note_c + note_e + note_g + arpeggio + kick
            fade_samples = int(0.15 * self.sound_generator.sample_rate)
            fade_in = np.linspace(0, 1, fade_samples)
            fade_out = np.linspace(1, 0, fade_samples)
            music[:fade_samples] *= fade_in
            music[-fade_samples:] *= fade_out
            music = music / np.max(np.abs(music))
            return self.sound_generator.create_stereo_sound(music, music, 0.4)
        else:
            wave = []
            for i in range(num_samples):
                t = i / self.sound_generator.sample_rate
                note1 = math.sin(2 * math.pi * 523 * t) * 0.22
                note2 = math.sin(2 * math.pi * 659 * t) * 0.18
                kick = math.sin(2 * math.pi * 80 * t) * 0.30 * (abs(math.sin(t * 4 * math.pi)) > 0.85)
                combined = note1 + note2 + kick
                wave.append([int(combined * 32767 * 0.4), int(combined * 32767 * 0.4)])
            return pygame.sndarray.make_sound(wave)

    def play_music(self, music_type):
        if not self.sound_enabled:
            return
        
        if self.current_music != music_type:
            try:
                self.music_channel.stop()
                
                if music_type == 'thriller':
                    self.music_channel.play(self.thriller_music, loops=-1)
                elif music_type == 'sad':
                    self.music_channel.play(self.sad_music, loops=-1)
                elif music_type == 'victory':
                    self.music_channel.play(self.victory_music, loops=-1)
                
                self.current_music = music_type
            except Exception as e:
                print(f"❌ Music playback error: {e}")

    def stop_music(self):
        if self.music_channel:
            self.music_channel.stop()
        self.current_music = None

    def play_sound(self, sound_type):
        if not self.sound_enabled:
            return
        
        try:
            if sound_type == 'shoot':
                self.shoot_sound.play()
            elif sound_type == 'explosion':
                self.explosion_sound.play()
            elif sound_type == 'heart_break':
                self.glass_break_sound.play()
            elif sound_type == 'powerup':
                self.powerup_sound.play()
        except Exception as e:
            print(f"❌ Sound effect error: {e}")

    def create_stars(self):
        return [[random.randint(0, WIDTH), random.randint(0, HEIGHT), random.uniform(0.2, 0.8)] for _ in range(150)]

    def screen_shake(self, intensity=20, duration=30):
        self.shake_amount = intensity
        self.shake_duration = duration

    def create_screen_glass_shatter(self):
        center_x, center_y = WIDTH // 2, HEIGHT // 2
        
        for _ in range(40):
            x = center_x + random.randint(-300, 300)
            y = center_y + random.randint(-250, 250)
            
            num_points = random.choice([3, 4])
            points = []
            for i in range(num_points):
                angle = (i / num_points) * math.pi * 2
                dist = random.randint(25, 60)
                px = x + math.cos(angle) * dist
                py = y + math.sin(angle) * dist
                points.append([px, py])
            
            vx = random.uniform(-4, 4)
            vy = random.uniform(1, 6)
            rotation = random.uniform(-6, 6)
            
            self.screen_glass_shards.append({
                'points': points,
                'vx': vx,
                'vy': vy,
                'rotation': rotation,
                'alpha': 255,
                'depth': random.uniform(0.5, 1.5)
            })

    def create_heart_crack(self, heart_index):
        heart_x = 15 + heart_index * 35
        heart_y = 85
        
        num_cracks = random.randint(5, 8)
        for _ in range(num_cracks):
            angle = random.uniform(0, 2 * math.pi)
            length = random.randint(5, 12)
            start_x = heart_x + random.randint(-3, 3)
            start_y = heart_y + random.randint(-3, 3)
            end_x = start_x + math.cos(angle) * length
            end_y = start_y + math.sin(angle) * length
            
            self.heart_states[heart_index]['crack_lines'].append({
                'start': (int(start_x), int(start_y)),
                'end': (int(end_x), int(end_y))
            })
        
        self.heart_states[heart_index]['broken'] = True

    def reset_game(self):
        self.player = Player()
        self.bullets = []
        self.enemies = []
        self.powerups = []
        self.particles = []
        self.enemy_spawn_timer = 0
        
        self.heart_states = [{'broken': False, 'crack_lines': []} for _ in range(5)]
        self.ship_damage_level = 0
        self.screen_glass_shards = []

    def draw_heart(self, surface, x, y, color, broken=False, crack_lines=None):
        points = [
            (x, y + 8), (x - 8, y), (x - 8, y - 4), (x - 4, y - 8),
            (x, y - 6), (x + 4, y - 8), (x + 8, y - 4), (x + 8, y),
        ]
        
        if broken:
            broken_color = (100, 40, 40)
            pygame.draw.polygon(surface, broken_color, points)
            pygame.draw.polygon(surface, (80, 80, 80), points, 2)
            
            if crack_lines:
                for crack in crack_lines:
                    pygame.draw.line(surface, BLACK, crack['start'], crack['end'], 2)
                    pygame.draw.line(surface, (150, 150, 150), crack['start'], crack['end'], 1)
        else:
            pygame.draw.polygon(surface, color, points)
            pygame.draw.polygon(surface, WHITE, points, 2)

    def update_screen_glass_shards(self):
        for shard in self.screen_glass_shards[:]:
            for point in shard['points']:
                point[0] += shard['vx']
                point[1] += shard['vy']
            
            center_x = sum(p[0] for p in shard['points']) / len(shard['points'])
            center_y = sum(p[1] for p in shard['points']) / len(shard['points'])
            
            for point in shard['points']:
                dx = point[0] - center_x
                dy = point[1] - center_y
                angle = math.radians(shard['rotation'])
                point[0] = center_x + dx * math.cos(angle) - dy * math.sin(angle)
                point[1] = center_y + dx * math.sin(angle) + dy * math.cos(angle)
            
            shard['vy'] += 0.35
            shard['alpha'] = max(0, shard['alpha'] - 4)
            
            if shard['alpha'] > 0:
                depth = shard['depth']
                
                shadow_points = [[p[0] + 4 * depth, p[1] + 4 * depth] for p in shard['points']]
                shadow_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                pygame.draw.polygon(shadow_surf, (0, 0, 0, int(shard['alpha'] * 0.5)), shadow_points)
                self.screen.blit(shadow_surf, (0, 0))
                
                glass_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                glass_color = (200, 220, 255, int(shard['alpha'] * 0.8))
                pygame.draw.polygon(glass_surf, glass_color, shard['points'])
                self.screen.blit(glass_surf, (0, 0))
                
                if len(shard['points']) >= 3:
                    pygame.draw.line(self.screen, (255, 255, 255, int(shard['alpha'])),
                                   shard['points'][0], shard['points'][1], 2)
                
                edge_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
                pygame.draw.polygon(edge_surf, (180, 210, 255, int(shard['alpha'])), shard['points'], 2)
                self.screen.blit(edge_surf, (0, 0))
            
            if shard['points'][0][1] > HEIGHT + 100 or shard['alpha'] <= 0:
                self.screen_glass_shards.remove(shard)

    def can_click(self):
        current_time = pygame.time.get_ticks()
        if current_time - self.last_click_time > self.click_cooldown:
            self.last_click_time = current_time
            return True
        return False

    def draw_button_on_surface(self, surface, text, x, y, width, height, color, hover_color):
        mouse = pygame.mouse.get_pos()
        click = pygame.mouse.get_pressed()
        
        is_hover = x < mouse[0] < x + width and y < mouse[1] < y + height
        
        current_color = hover_color if is_hover else color
        pygame.draw.rect(surface, current_color, (x, y, width, height), border_radius=10)
        pygame.draw.rect(surface, WHITE, (x, y, width, height), 3, border_radius=10)
        
        text_surf = self.font_small.render(text, True, WHITE)
        text_rect = text_surf.get_rect(center=(x + width // 2, y + height // 2))
        surface.blit(text_surf, text_rect)
        
        return is_hover and click[0] and self.can_click()

    def draw_button(self, text, x, y, width, height, color, hover_color):
        mouse = pygame.mouse.get_pos()
        click = pygame.mouse.get_pressed()
        
        is_hover = x < mouse[0] < x + width and y < mouse[1] < y + height
        
        current_color = hover_color if is_hover else color
        pygame.draw.rect(self.screen, current_color, (x, y, width, height), border_radius=10)
        pygame.draw.rect(self.screen, WHITE, (x, y, width, height), 3, border_radius=10)
        
        text_surf = self.font_small.render(text, True, WHITE)
        text_rect = text_surf.get_rect(center=(x + width // 2, y + height // 2))
        self.screen.blit(text_surf, text_rect)
        
        return is_hover and click[0] and self.can_click()

    def menu_screen(self):
        self.stop_music()
        
        for y in range(HEIGHT):
            color_value = int(5 + (y / HEIGHT) * 30)
            pygame.draw.line(self.screen, (color_value, color_value, color_value + 20), (0, y), (WIDTH, y))
        
        for star in self.stars:
            pygame.draw.rect(self.screen, WHITE, (star[0], star[1], 2, 2))
        
        title_y = 80 + math.sin(pygame.time.get_ticks() / 500) * 10
        
        for offset in range(10, 0, -2):
            alpha = 50 - offset * 3
            glow_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            glow_text = self.font_large.render("SPACE SHOOTER", True, (*CYAN, alpha))
            glow_rect = glow_text.get_rect(center=(WIDTH // 2 + offset//2, title_y + offset//2))
            glow_surf.blit(glow_text, glow_rect)
            self.screen.blit(glow_surf, (0, 0))
        
        title = self.font_large.render("SPACE SHOOTER", True, CYAN)
        title_rect = title.get_rect(center=(WIDTH // 2, title_y))
        self.screen.blit(title, title_rect)
        
        subtitle_color = (255, 255, int(abs(math.sin(pygame.time.get_ticks() / 300)) * 255))
        subtitle = self.font_small.render("Cosmic Battle", True, subtitle_color)
        subtitle_rect = subtitle.get_rect(center=(WIDTH // 2, 150))
        self.screen.blit(subtitle, subtitle_rect)
        
        for i in range(3):
            angle = pygame.time.get_ticks() / 1000 + i * (math.pi * 2 / 3)
            x = WIDTH // 2 + math.cos(angle) * 200
            y = 120 + math.sin(angle) * 30
            pygame.draw.circle(self.screen, ORANGE, (int(x), int(y)), 3)
        
        if self.draw_button("PLAY GAME", WIDTH // 2 - 180, 250, 360, 60, GREEN, (0, 200, 0)):
            self.state = 'level_select'
        
        if self.draw_button("HOW TO PLAY", WIDTH // 2 - 180, 330, 360, 60, (50, 100, 255), (100, 150, 255)):
            self.state = 'manual'
        
        sound_text = f"SOUND: {'ON' if self.sound_enabled else 'OFF'}"
        if self.draw_button(sound_text, WIDTH // 2 - 180, 410, 360, 60, (100, 100, 100), (150, 150, 150)):
            self.sound_enabled = not self.sound_enabled
            if self.sound_enabled:
                self.play_sound('powerup')
        
        footer = self.font_tiny.render("v2.0 Enhanced | Professional Audio Edition", True, (100, 100, 100))
        footer_rect = footer.get_rect(center=(WIDTH // 2, HEIGHT - 30))
        self.screen.blit(footer, footer_rect)

    def level_select_screen(self):
        self.stop_music()
        self.screen.fill(BLACK)
        
        title = self.font_medium.render("SELECT LEVEL", True, CYAN)
        title_rect = title.get_rect(center=(WIDTH // 2, 50))
        self.screen.blit(title, title_rect)
        
        for i in range(1, 6):
            row = (i - 1) // 3
            col = (i - 1) % 3
            x = 100 + col * 220
            y = 150 + row * 150
            
            is_unlocked = i in self.unlocked_levels
            color = (0, 150, 200) if is_unlocked else (50, 50, 50)
            
            pygame.draw.rect(self.screen, color, (x, y, 180, 120), border_radius=10)
            pygame.draw.rect(self.screen, WHITE, (x, y, 180, 120), 3, border_radius=10)
            
            level_text = self.font_medium.render(f"Level {i}", True, WHITE)
            level_rect = level_text.get_rect(center=(x + 90, y + 30))
            self.screen.blit(level_text, level_rect)
            
            if is_unlocked:
                score_text = self.font_tiny.render(f"High: {self.high_scores[i]}", True, YELLOW)
                score_rect = score_text.get_rect(center=(x + 90, y + 65))
                self.screen.blit(score_text, score_rect)
                
                target_text = self.font_tiny.render(f"Target: {LEVEL_CONFIG[i]['target_score']}", True, GREEN)
                target_rect = target_text.get_rect(center=(x + 90, y + 90))
                self.screen.blit(target_text, target_rect)
                
                mouse = pygame.mouse.get_pos()
                click = pygame.mouse.get_pressed()
                if x < mouse[0] < x + 180 and y < mouse[1] < y + 120 and click[0] and self.can_click():
                    self.current_level = i
                    self.reset_game()
                    self.score = 0
                    self.lives = 3
                    self.state = 'playing'
            else:
                lock_text = self.font_small.render("LOCKED", True, (150, 150, 150))
                lock_rect = lock_text.get_rect(center=(x + 90, y + 60))
                self.screen.blit(lock_text, lock_rect)
        
        if self.draw_button("BACK", WIDTH // 2 - 100, 500, 200, 50, RED, (255, 100, 100)):
            self.state = 'menu'

    def manual_screen(self):
        self.stop_music()
        self.screen.fill(BLACK)
        
        title = self.font_medium.render("HOW TO PLAY", True, CYAN)
        title_rect = title.get_rect(center=(WIDTH // 2, 40))
        self.screen.blit(title, title_rect)
        
        content_surface = pygame.Surface((WIDTH - 100, 800))
        content_surface.fill((10, 10, 30))
        
        instructions = [
            ("CONTROLS:", YELLOW, True),
            ("Arrow Keys / WASD - Move your ship", WHITE, False),
            ("Space / Enter - Shoot", WHITE, False),
            ("", WHITE, False),
            ("OBJECTIVE:", YELLOW, True),
            ("Destroy UFOs to score points and reach", WHITE, False),
            ("the target score for each level!", WHITE, False),
            ("", WHITE, False),
            ("ENEMY TYPES:", YELLOW, True),
            ("Red UFO - 50 points (Basic)", RED, False),
            ("Purple UFO - 75 points (Fast)", PURPLE, False),
            ("Orange UFO - 150 points (Tank)", ORANGE, False),
            ("", WHITE, False),
            ("POWER-UPS:", YELLOW, True),
            ("Pink - Restores 1 life & repairs ship", PINK, False),
            ("Yellow - +50 bonus points", YELLOW, False),
            ("", WHITE, False),
            ("NEW FEATURES:", CYAN, True),
            ("* Hearts break and stay broken!", RED, False),
            ("* Ship gets damaged after each crash", ORANGE, False),
            ("* Screen shatters with glass effect", WHITE, False),
            ("* Dynamic professional audio system", GREEN, False),
            ("", WHITE, False),
            ("TIP: Keep moving to avoid enemies!", GREEN, False),
            ("Collect power-ups to survive longer!", GREEN, False),
        ]
        
        y = 20
        for text, color, is_header in instructions:
            font = self.font_small if is_header else self.font_tiny
            text_surf = font.render(text, True, color)
            text_rect = text_surf.get_rect(centerx=content_surface.get_width() // 2, top=y)
            content_surface.blit(text_surf, text_rect)
            y += 35 if is_header else 30
        
        scroll_text = self.font_tiny.render("Use Mouse Wheel to Scroll", True, (150, 150, 150))
        scroll_rect = scroll_text.get_rect(center=(WIDTH // 2, HEIGHT - 80))
        self.screen.blit(scroll_text, scroll_rect)
        
        visible_area = pygame.Rect(50, 90, WIDTH - 100, 400)
        self.screen.set_clip(visible_area)
        self.screen.blit(content_surface, (50, 90 - self.manual_scroll))
        self.screen.set_clip(None)
        
        scrollbar_height = 400
        content_height = 800
        scrollbar_pos = (self.manual_scroll / (content_height - 400)) * (scrollbar_height - 50) if content_height > 400 else 0
        pygame.draw.rect(self.screen, (50, 50, 50), (WIDTH - 40, 90, 20, scrollbar_height), border_radius=10)
        pygame.draw.rect(self.screen, CYAN, (WIDTH - 40, 90 + scrollbar_pos, 20, 50), border_radius=10)
        
        if self.draw_button("BACK", WIDTH // 2 - 100, 520, 200, 50, RED, (255, 100, 100)):
            self.state = 'menu'
            self.manual_scroll = 0

    def play_game(self):
        config = LEVEL_CONFIG[self.current_level]
        
        if self.lives == 1:
            self.play_music('thriller')
        elif self.score >= config['target_score'] * 0.8:
            self.play_music('victory')
        else:
            self.play_music('thriller')
        
        offset_x, offset_y = 0, 0
        if self.shake_duration > 0:
            offset_x = random.randint(-self.shake_amount, self.shake_amount)
            offset_y = random.randint(-self.shake_amount, self.shake_amount)
            self.shake_duration -= 1
            if self.shake_duration == 0:
                self.shake_amount = 0
        
        temp_surface = pygame.Surface((WIDTH, HEIGHT))
        temp_surface.fill(config['bg'])
        
        for star in self.stars:
            star[1] += star[2]
            if star[1] > HEIGHT:
                star[1] = 0
                star[0] = random.randint(0, WIDTH)
            pygame.draw.rect(temp_surface, WHITE, (star[0], star[1], 2, 2))
        
        game_frozen = self.level_complete
        
        if not game_frozen:
            self.player.update()
            self.player.set_damage_level(self.ship_damage_level)
            
            keys = pygame.key.get_pressed()
            if (keys[pygame.K_SPACE] or keys[pygame.K_RETURN]) and self.player.shoot_cooldown <= 0:
                self.bullets.append(Bullet(self.player.x + 22, self.player.y))
                self.player.shoot_cooldown = 15
                self.play_sound('shoot')
            
            if self.player.shoot_cooldown > 0:
                self.player.shoot_cooldown -= 1
            
            for bullet in self.bullets[:]:
                bullet.update()
                if bullet.y < 0:
                    self.bullets.remove(bullet)
            
            self.enemy_spawn_timer += 1
            if self.enemy_spawn_timer > config['spawn_rate']:
                enemy_type = random.choice(['basic'] * 6 + ['fast'] * 3 + ['tank'] * 1)
                self.enemies.append(Enemy(random.randint(20, WIDTH - 60), -40, enemy_type, 
                                        config['enemy_speed'], config['enemy_health']))
                self.enemy_spawn_timer = 0
            
            for enemy in self.enemies[:]:
                enemy.update()
                
                if enemy.y > HEIGHT:
                    self.enemies.remove(enemy)
                    continue
                
                if self.check_collision(enemy, self.player):
                    self.enemies.remove(enemy)
                    
                    if self.lives > 0:
                        heart_to_break = self.lives - 1
                        if not self.heart_states[heart_to_break]['broken']:
                            self.create_heart_crack(heart_to_break)
                            self.play_sound('heart_break')
                        
                        self.ship_damage_level = min(5, self.ship_damage_level + 1)
                        self.lives -= 1
                        self.create_explosion(enemy.x + 20, enemy.y + 20, RED)
                        self.play_sound('explosion')
                        self.screen_shake(20, 35)
                        self.create_screen_glass_shatter()
                        
                        if self.lives <= 0:
                            self.state = 'game_over'
            
            for bullet in self.bullets[:]:
                for enemy in self.enemies[:]:
                    if self.check_collision(bullet, enemy):
                        if bullet in self.bullets:
                            self.bullets.remove(bullet)
                        
                        enemy.health -= 1
                        
                        if enemy.health <= 0:
                            self.score += enemy.points
                            self.create_explosion(enemy.x + 20, enemy.y + 20, ORANGE)
                            self.play_sound('explosion')
                            
                            if enemy in self.enemies:
                                self.enemies.remove(enemy)
                            
                            if random.random() < 0.15:
                                powerup_type = random.choice(['health', 'points'])
                                self.powerups.append(Powerup(enemy.x, enemy.y, powerup_type))
                        
                        break
            
            for powerup in self.powerups[:]:
                powerup.update()
                
                if powerup.y > HEIGHT:
                    self.powerups.remove(powerup)
                    continue
                
                if self.check_collision(powerup, self.player):
                    if powerup.type == 'health':
                        if self.lives < 5:
                            self.lives += 1
                            
                            for i in range(5):
                                if self.heart_states[i]['broken']:
                                    self.heart_states[i]['broken'] = False
                                    self.heart_states[i]['crack_lines'] = []
                                    break
                            
                            self.ship_damage_level = max(0, self.ship_damage_level - 1)
                    elif powerup.type == 'points':
                        self.score += 50
                    
                    self.powerups.remove(powerup)
                    self.play_sound('powerup')
            
            for particle in self.particles[:]:
                particle.update()
                if particle.life <= 0:
                    self.particles.remove(particle)
            
            if self.score >= config['target_score'] and not self.level_complete:
                self.level_complete = True
                next_level = self.current_level + 1
                
                if next_level <= 5 and next_level not in self.unlocked_levels:
                    self.unlocked_levels.append(next_level)
                
                self.high_scores[self.current_level] = max(self.high_scores[self.current_level], self.score)
                self.play_music('victory')
        
        self.player.draw(temp_surface)
        
        for bullet in self.bullets:
            bullet.draw(temp_surface)
        
        for enemy in self.enemies:
            enemy.draw(temp_surface)
        
        for powerup in self.powerups:
            powerup.draw(temp_surface)
        
        for particle in self.particles:
            particle.draw(temp_surface)
        
        for i in range(5):
            heart_broken = self.heart_states[i]['broken']
            crack_lines = self.heart_states[i]['crack_lines'] if heart_broken else None
            
            if i >= self.lives and not heart_broken:
                self.draw_heart(temp_surface, 15 + i * 35, 85, (60, 60, 60), False, None)
            else:
                self.draw_heart(temp_surface, 15 + i * 35, 85, RED, heart_broken, crack_lines)
        
        score_text = self.font_small.render(f"Score: {self.score}", True, WHITE)
        temp_surface.blit(score_text, (10, 10))
        
        level_text = self.font_small.render(f"Level: {self.current_level}", True, WHITE)
        temp_surface.blit(level_text, (10, 45))
        
        target_text = self.font_small.render(f"Target: {config['target_score']}", True, GREEN)
        target_rect = target_text.get_rect(topright=(WIDTH - 10, 10))
        temp_surface.blit(target_text, target_rect)
        
        if self.ship_damage_level > 0:
            damage_text = self.font_tiny.render(f"Ship Damage: {self.ship_damage_level}/5", True, ORANGE)
            temp_surface.blit(damage_text, (10, 115))
        
        if self.level_complete:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 150))
            temp_surface.blit(overlay, (0, 0))
            
            complete_text = self.font_large.render("LEVEL COMPLETE!", True, GREEN)
            complete_rect = complete_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 100))
            temp_surface.blit(complete_text, complete_rect)
            
            score_display = self.font_medium.render(f"Score: {self.score}", True, YELLOW)
            score_rect = score_display.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 40))
            temp_surface.blit(score_display, score_rect)
            
            if self.current_level < 5:
                if self.draw_button_on_surface(temp_surface, "NEXT LEVEL >>", WIDTH // 2 - 100, 
                                              HEIGHT // 2 + 20, 200, 60, GREEN, (0, 255, 0)):
                    self.current_level += 1
                    self.reset_game()
                    self.score = 0
                    self.lives = 3
                    self.level_complete = False
            else:
                complete_all = self.font_medium.render("ALL LEVELS COMPLETE!", True, CYAN)
                complete_all_rect = complete_all.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 20))
                temp_surface.blit(complete_all, complete_all_rect)
            
            if self.draw_button_on_surface(temp_surface, "MAIN MENU", WIDTH // 2 - 100, 
                                          HEIGHT // 2 + 80, 200, 60, RED, (255, 100, 100)):
                self.state = 'menu'
                self.level_complete = False
        
        if self.draw_button_on_surface(temp_surface, "EXIT", WIDTH - 120, HEIGHT - 60, 
                                      110, 40, RED, (255, 100, 100)):
            self.state = 'menu'
            self.level_complete = False
        
        self.screen.blit(temp_surface, (offset_x, offset_y))
        self.update_screen_glass_shards()

    def game_over_screen(self):
        self.play_music('sad')
        self.screen.fill(BLACK)
        
        title = self.font_large.render("GAME OVER", True, RED)
        title_rect = title.get_rect(center=(WIDTH // 2, 100))
        self.screen.blit(title, title_rect)
        
        level_text = self.font_medium.render(f"Level {self.current_level}", True, WHITE)
        level_rect = level_text.get_rect(center=(WIDTH // 2, 200))
        self.screen.blit(level_text, level_rect)
        
        score_text = self.font_medium.render(f"Score: {self.score}", True, YELLOW)
        score_rect = score_text.get_rect(center=(WIDTH // 2, 260))
        self.screen.blit(score_text, score_rect)
        
        config = LEVEL_CONFIG[self.current_level]
        if self.score >= config['target_score']:
            status = self.font_small.render("Level Complete!", True, GREEN)
        else:
            status = self.font_small.render(f"Target: {config['target_score']}", True, WHITE)
        status_rect = status.get_rect(center=(WIDTH // 2, 320))
        self.screen.blit(status, status_rect)
        
        if self.draw_button("RETRY", WIDTH // 2 - 320, 400, 200, 60, GREEN, (0, 200, 0)):
            self.reset_game()
            self.score = 0
            self.lives = 3
            self.state = 'playing'
        
        if self.draw_button("LEVELS", WIDTH // 2 - 100, 400, 200, 60, (0, 100, 200), (0, 150, 255)):
            self.state = 'level_select'
        
        if self.draw_button("MENU", WIDTH // 2 + 120, 400, 200, 60, RED, (255, 100, 100)):
            self.state = 'menu'

    def check_collision(self, obj1, obj2):
        return (obj1.x < obj2.x + obj2.width and 
                obj1.x + obj1.width > obj2.x and
                obj1.y < obj2.y + obj2.height and 
                obj1.y + obj1.height > obj2.y)

    def create_explosion(self, x, y, color):
        for _ in range(20):
            self.particles.append(Particle(x, y, color))

    def run(self):
        running = True
        while running:
            self.clock.tick(FPS)
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 4:
                        if self.state == 'manual':
                            self.manual_scroll = max(0, self.manual_scroll - 30)
                    elif event.button == 5:
                        if self.state == 'manual':
                            self.manual_scroll = min(400, self.manual_scroll + 30)
            
            if self.state == 'menu':
                self.menu_screen()
            elif self.state == 'level_select':
                self.level_select_screen()
            elif self.state == 'manual':
                self.manual_screen()
            elif self.state == 'playing':
                self.play_game()
            elif self.state == 'game_over':
                self.game_over_screen()
            
            pygame.display.flip()
        
        self.stop_music()
        pygame.quit()
        sys.exit()

class Player:
    def __init__(self):
        self.x = WIDTH // 2 - 25
        self.y = HEIGHT - 80
        self.width = 50
        self.height = 50
        self.speed = 5
        self.shoot_cooldown = 0
        self.damage_level = 0

    def set_damage_level(self, level):
        self.damage_level = level

    def update(self):
        keys = pygame.key.get_pressed()
        
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.x = max(0, self.x - self.speed)
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.x = min(WIDTH - self.width, self.x + self.speed)
        
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            self.y = max(0, self.y - self.speed)
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            self.y = min(HEIGHT - self.height, self.y + self.speed)

    def draw(self, screen):
        cx, cy = self.x + 25, self.y + 25
        
        damage_factor = 1.0 - (self.damage_level * 0.15)
        base_cyan = CYAN
        ship_color = (
            int(base_cyan[0] * damage_factor),
            int(base_cyan[1] * damage_factor),
            int(base_cyan[2] * damage_factor)
        )
        
        points = [(cx, cy - 25), (cx - 20, cy + 10), (cx - 12, cy + 20),
                 (cx, cy + 15), (cx + 12, cy + 20), (cx + 20, cy + 10)]
        pygame.draw.polygon(screen, ship_color, points)
        pygame.draw.polygon(screen, WHITE, points, 2)
        
        cockpit_color = (
            int(255 * damage_factor),
            int(255 * damage_factor),
            255
        )
        pygame.draw.ellipse(screen, cockpit_color, (cx - 6, cy - 18, 12, 20))
        
        pygame.draw.circle(screen, RED, (cx - 18, cy + 8), 3)
        pygame.draw.circle(screen, GREEN, (cx + 18, cy + 8), 3)
        
        glow = abs(math.sin(pygame.time.get_ticks() / 100)) * 0.3 + 0.7
        glow *= damage_factor
        color = (int(255 * glow), int(100 * glow), 0)
        pygame.draw.ellipse(screen, color, (cx - 13, cy + 14, 6, 12))
        pygame.draw.ellipse(screen, color, (cx + 7, cy + 14, 6, 12))
        
        if self.damage_level > 2:
            if random.random() < 0.1:
                smoke_x = cx + random.randint(-10, 10)
                smoke_y = cy + 20
                pygame.draw.circle(screen, (100, 100, 100), (smoke_x, smoke_y), 2)

class Bullet:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.width = 4
        self.height = 15
        self.speed = 8

    def update(self):
        self.y -= self.speed

    def draw(self, screen):
        pygame.draw.rect(screen, GREEN, (self.x, self.y, self.width, self.height))

class Enemy:
    def __init__(self, x, y, enemy_type, base_speed, base_health):
        self.x = x
        self.y = y
        self.type = enemy_type
        
        if enemy_type == 'fast':
            self.width = self.height = 30
            self.speed = base_speed * 1.5
            self.health = self.max_health = base_health
            self.points = 75
            self.color = PURPLE
        elif enemy_type == 'tank':
            self.width = self.height = 45
            self.speed = base_speed * 0.7
            self.health = self.max_health = base_health * 2
            self.points = 150
            self.color = ORANGE
        else:
            self.width = self.height = 40
            self.speed = base_speed
            self.health = self.max_health = base_health
            self.points = 50
            self.color = RED
        
        self.angle = 0

    def update(self):
        self.y += self.speed
        self.angle += 2

    def draw(self, screen):
        cx, cy = self.x + self.width // 2, self.y + self.height // 2
        
        pygame.draw.ellipse(screen, self.color, (cx - self.width // 2, cy - 5, 
                                                 self.width, self.height // 2))
        
        dome_color = tuple(min(c + 50, 255) for c in self.color)
        pygame.draw.ellipse(screen, dome_color, (cx - self.width // 3, cy - self.height // 3,
                                                 self.width // 1.5, self.height // 1.5))
        
        for i in range(6):
            angle = math.radians(i * 60 + self.angle)
            lx = cx + math.cos(angle) * (self.width // 2.5)
            ly = cy + math.sin(angle) * (self.height // 6)
            light_color = YELLOW if (i + self.angle // 20) % 2 == 0 else CYAN
            pygame.draw.circle(screen, light_color, (int(lx), int(ly)), 2)
        
        pygame.draw.ellipse(screen, WHITE, (cx - self.width // 2, cy - 5, 
                                           self.width, self.height // 2), 2)
        
        health_percent = self.health / self.max_health
        pygame.draw.rect(screen, RED, (self.x, self.y - 10, self.width, 4))
        pygame.draw.rect(screen, GREEN, (self.x, self.y - 10, self.width * health_percent, 4))

class Powerup:
    def __init__(self, x, y, powerup_type):
        self.x = x
        self.y = y
        self.width = self.height = 25
        self.speed = 2
        self.type = powerup_type
        self.angle = 0

    def update(self):
        self.y += self.speed
        self.angle += 5

    def draw(self, screen):
        cx, cy = self.x + 12, self.y + 12
        color = PINK if self.type == 'health' else YELLOW
        
        surface = pygame.Surface((25, 25), pygame.SRCALPHA)
        pygame.draw.rect(surface, color, (0, 0, 24, 24))
        rotated = pygame.transform.rotate(surface, self.angle)
        rect = rotated.get_rect(center=(cx, cy))
        screen.blit(rotated, rect)

class Particle:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.vx = random.uniform(-3, 3)
        self.vy = random.uniform(-3, 3)
        self.size = random.randint(2, 5)
        self.life = 30
        self.color = color
        self.width = self.height = self.size

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.life -= 1

    def draw(self, screen):
        if self.life > 0:
            pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.size)

if __name__ == "__main__":
    print("\n" + "="*70)
    print("  SPACE SHOOTER - ENHANCED EDITION")
    print("  Professional Audio System v1.0")
    print("="*70 + "\n")
    
    game = Game()
    game.run()