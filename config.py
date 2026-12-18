import pygame
pygame.mixer.init()

# Screen dimensions and FPS
SCREEN_WIDTH = 1088
SCREEN_HEIGHT = 832
TILESIZE = 64
FPS = 60

# Layers
GROUND_LAYER = 1
BLOCK_LAYER = 2
DOOR_LAYER = 3
ENEMY_LAYER = 4
PLAYER_LAYER = 5
GUI_LAYER = 6

PLAYER_SPEED = 4

# Colours
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
GLOWBLUE = (55, 75, 255)
DARKGLOWBLUE = (68, 68, 208)
BLUE = (0, 0, 255)
GREY = (130, 130, 130)

# Fonts
FONT = "img/alagard.ttf"
ALT_FONT = "img/Verdana-Bold.ttf"

# Sounds
pygame.mixer.set_num_channels(2)  # Set up multiple channels
other_channel = pygame.mixer.Channel(0)
door_channel = pygame.mixer.Channel(1)

wrong_sound = pygame.mixer.Sound("img/wrong.mp3")
wrong_sound.set_volume(0.5)

damage_sound = pygame.mixer.Sound("img/damage.mp3")
damage_sound.set_volume(0.5)

intro_sound = pygame.mixer.Sound("img/intro.mp3")
intro_sound.set_volume(0.5)

death_sound = pygame.mixer.Sound("img/death.mp3")
death_sound.set_volume(0.2)

click_sound = pygame.mixer.Sound("img/click.mp3")
click_sound.set_volume(0.5)

door_sound = pygame.mixer.Sound("img/door.mp3")
door_sound.set_volume(0.6)


battle_text_list = [
    ["The knight steps into the dungeon, armour clanking in the eerie silence.",
     "Steel boots echo as the knight ventures deeper.",
     "The knight marches into the shadowy dungeon ahead."],
    ["An enemy leaps from the shadows, but the knight cuts it down mid-air!",
     "An enemy lunges, only to meet the knight's flashing blade.",
     "The knight braces, using a shield to repel the oncoming monsters.",
     "The knight's blade arcs downward, striking true with a metallic clang!",
     "The knight delivers a crushing blow, sending the foe reeling back!",
     "The enemy lunges, but the knight parries and disarms them in one motion!",
     "The knight ducks under a wild swing, then jabs upward!",
     "The knight's sword carves through the enemy's defenses!",
     "The knight slices an enemy mid-leap.",
     "The knight braces with a shield.",
     "A swift slice rings in the air!",
     "A sword sliced the air!",
     "The enemy is put to rest.",
     "Liberation is granted.",
     "A clean cut ends it.",
     "The knight strikes true!",
     "The blade finds its mark.",
     "A swift slash lands!",
     "The knight's longsword bites deep.",
     "The foe crumples."
     ],
]

allowed_keys = [pygame.K_EXCLAIM,
                pygame.K_QUOTEDBL,
                pygame.K_COMMA,
                pygame.K_PERIOD,
                pygame.K_COLON,
                pygame.K_SEMICOLON,
                pygame.K_QUESTION,
                pygame.K_SPACE,
                pygame.K_a,
                pygame.K_b,
                pygame.K_c,
                pygame.K_d,
                pygame.K_e,
                pygame.K_f,
                pygame.K_g,
                pygame.K_h,
                pygame.K_i,
                pygame.K_j,
                pygame.K_k,
                pygame.K_l,
                pygame.K_m,
                pygame.K_n,
                pygame.K_o,
                pygame.K_p,
                pygame.K_q,
                pygame.K_r,
                pygame.K_s,
                pygame.K_t,
                pygame.K_u,
                pygame.K_v,
                pygame.K_w,
                pygame.K_x,
                pygame.K_y,
                pygame.K_z]