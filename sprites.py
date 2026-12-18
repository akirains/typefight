import pygame, math, random
from config import *

class Spritesheet:
    def __init__(self, file) -> None:
        self.sheet = pygame.image.load(file).convert()

    def get_sprite(self, x, y, width, height) -> None:
        # Cut out sprite from sheet
        sprite = pygame.Surface([width, height])
        sprite.blit(self.sheet, (0,0), (x, y, width, height))
        sprite.set_colorkey(GREEN)
        return sprite

class Entity(pygame.sprite.Sprite):
    def __init__(self, game, x:int, y:int) -> None:
        # Initialise
        self.game = game
        pygame.sprite.Sprite.__init__(self, self.groups)

        self.init_map_x = x - 1
        self.init_map_y = y - 1
        self.x = x * TILESIZE
        self.y = y * TILESIZE
        self.height = TILESIZE

        # Temp variables for movement
        self.x_change = 0
        self.y_change = 0

        self.animation_loop = 1

        self.image = pygame.Surface([self.width, self.height])

        self.rect = self.image.get_rect()
        self.rect.x = self.x
        self.rect.y = self.y

    def update(self) -> None:
        # Update movement and animation
        self.movement()
        self.animate()

        # Check for collisions
        self.rect.x += self.x_change
        self.collide_blocks('x')
        self.rect.y += self.y_change
        self.collide_blocks('y')

        self.x_change = 0
        self.y_change = 0

    def animate(self) -> None:        
        animations = [self.spritesheet.get_sprite(vec[0], vec[1], self.width, self.height)
                    for vec in self.animations_dict[self.facing]]
        
        # Check movement in current facing direction
        if self.facing in ['up', 'down']:
            var_to_check = self.y_change
        else:
            var_to_check = self.x_change

        if var_to_check == 0:
            self.image = animations[0]  # Still frame

        else:
            # Animation, loop through frames
            self.image = animations[math.floor(self.animation_loop)]
            self.animation_loop += 0.05
            if self.animation_loop >= len(animations):
                self.animation_loop = 1
    
    def collide_blocks(self, direction):
        hits = pygame.sprite.spritecollide(self, self.game.blocks, False) # Check if entity's rect is inside any block rects
        if hits:
            # Lines up entity rect with block width then moves back a tile
            if direction == 'x':
                if self.x_change > 0:
                    self.rect.x = hits[0].rect.left - self.rect.width
                if self.x_change < 0:
                    self.rect.x = hits[0].rect.right
            elif direction == 'y':
                if self.y_change > 0:
                    self.rect.y = hits[0].rect.top - self.rect.height
                if self.y_change < 0:
                    self.rect.y = hits[0].rect.bottom
            return True  # Collision occurred
        return False  # No collision

class Player(Entity):
    # Player animations
    animations_dict = {
        'down':[[14,4], [78,4], [142,4]],
        'up':[[14,68], [78,68], [142,68]],
        'left':[[14,196], [78,196], [142,196]],
        'right':[[14,132], [78,132], [142,132]],
    }

    def __init__(self, game, x:int, y:int) -> None:
        # Initialise
        self.game = game
        self._layer = PLAYER_LAYER
        self.groups = self.game.all_sprites, self.game.player
        self.spritesheet = self.game.character_spritesheet
        self.width = 48
        self.game.player_map_x = x - 1
        self.game.player_map_y = y - 1
        super().__init__(game, x, y)

        self.facing = 'down'

    def update(self) -> None:
        super().update()  # Uses entity update
        self.collide_enemy()  # Check collisions with enemies
        self.game.check_completion(self)  # Check if level is complete

    def animate(self) -> None:
        # Determine facing direction based on actual movement
        if abs(self.x_change) > abs(self.y_change):
            # Horizontal movement dominant
            self.facing = 'right' if self.x_change > 0 else 'left'
        elif abs(self.y_change) > 0:
            # Vertical movement dominant
            self.facing = 'down' if self.y_change > 0 else 'up'
        # If both are equal (perfect diagonal), maintain previous facing
        super().animate()

    def movement(self) -> None:
        if self.game.in_battle == False:
            # Movement with keys
            keys = pygame.key.get_pressed()

            if keys[pygame.K_w] or keys[pygame.K_UP]:
                self.y_change -= PLAYER_SPEED
                self.facing = 'up'

            if keys[pygame.K_s] or keys[pygame.K_DOWN]:
                self.y_change += PLAYER_SPEED
                self.facing = 'down'
            
            if keys[pygame.K_a] or keys[pygame.K_LEFT]:
                self.x_change -= PLAYER_SPEED
                self.facing = 'left'
            
            if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
                self.x_change += PLAYER_SPEED
                self.facing = 'right'
            
            # Normalise diagonal movement speed to be the same as basic directions
            if self.x_change != 0 and self.y_change != 0:
                self.x_change *= 0.7071  # 1/sqrt(2)
                self.y_change *= 0.7071

            if self.x_change != 0 or self.y_change != 0:
                self.game.player_x += self.x_change
                self.game.player_y += self.y_change
                self.game.not_moved = False

    def collide_enemy(self) -> None:
        if not self.game.in_battle:  # Only start battle if not already in one
            hits = pygame.sprite.spritecollide(self, self.game.enemies, False)
            if hits:
                self.game.start_battle(hits[0])

    def collide_blocks(self, direction):
        if not super().collide_blocks(direction):  # Only move camera if no collision
            self.move_camera(direction)
    
    def move_camera(self, direction) -> None:
        # Move camera according to direction
        if direction == 'x':
            for sprite in self.game.all_sprites:
                sprite.rect.x -= self.x_change

        if direction == 'y':
            for sprite in self.game.all_sprites:
                sprite.rect.y -= self.y_change

class Enemy(Entity):
    def __init__(self, game, x:int, y:int, type:list) -> None:
        # Initialise
        self.game = game

        self.groups = self.game.all_sprites, self.game.enemies
        self._layer = ENEMY_LAYER
        self.spritesheet = self.game.enemy_spritesheet
        self.width = TILESIZE

        super().__init__(game, x, y)

        self.facing = 'left'
        self.name = type[0]
        self.animations_dict = type[1]
        self.battle_sprite_info = type[2]
        self.battle_timer_speed = self.game.avg_battle_timer + type[3]
        
        # Choose random maximum travel and speed
        self.max_travel = random.randint(8, self.game.mapsize*TILESIZE)
        self.speed = random.randint(1,3+self.game.level)

        self.movement_loop = 0

    def movement(self):
        # Movement loops left and right
        if self.game.in_battle == False:
            if self.facing == 'left':
                self.x_change -= self.speed
                self.movement_loop -= 1
                if self.movement_loop <= -self.max_travel:
                    self.facing = 'right'

            if self.facing == 'right':
                self.x_change += self.speed
                self.movement_loop += 1
                if self.movement_loop >= self.max_travel:
                    self.facing = 'left'
    
    def collide_blocks(self, direction):
        # Check collisions with blocks
        if super().collide_blocks(direction):
            if self.x_change > 0:  # Moving right
                self.facing = 'left'
            if self.x_change < 0:  # Moving left
                self.facing = 'right'

class Block(pygame.sprite.Sprite):
    def __init__(self, game, x:int, y:int) -> None:
        # Initialise
        self.game = game
        if hasattr(self, '_layer') == False:
            self._layer = BLOCK_LAYER
        self.groups = self.game.all_sprites, self.game.blocks
        pygame.sprite.Sprite.__init__(self, self.groups)
        
        self.x = x * TILESIZE
        self.y = y * TILESIZE
        self.width = TILESIZE
        self.height = TILESIZE

        self.image = pygame.Surface([self.width, self.height])
        self.image = self.game.terrain_spritesheet.get_sprite(1856, 1480, self.width, self.height)

        self.rect = self.image.get_rect()
        self.rect.x = self.x
        self.rect.y = self.y

class Door(pygame.sprite.Sprite):
    def __init__(self, game, x:int, y:int) -> None:
        # Initialise
        self.game = game
        self._layer = DOOR_LAYER
        self.groups = self.game.all_sprites, self.game.door
        pygame.sprite.Sprite.__init__(self, self.groups)
        
        self.x = x * TILESIZE
        self.y = y * TILESIZE
        self.width = TILESIZE
        self.height = TILESIZE

        self.image = pygame.Surface([self.width, self.height])
        self.image = self.game.terrain_spritesheet.get_sprite(1786, 1480, self.width, self.height)

        self.rect = self.image.get_rect()
        self.rect.x = self.x
        self.rect.y = self.y
    
    def update(self) -> None:
        # Update image according to enemies alive/dead
        if not self.game.enemies:  # If all enemies are dead, activated door image
            self.image = self.game.terrain_spritesheet.get_sprite(1716, 1480, self.width, self.height)
        else:  # If enemies are alive, deactivated door image
            self.image = self.game.terrain_spritesheet.get_sprite(1786, 1480, self.width, self.height)

class Ground(pygame.sprite.Sprite):
    def __init__(self, game, x:int, y:int) -> None:
        # Initialise
        self.game = game
        self._layer = GROUND_LAYER
        self.groups = self.game.all_sprites
        pygame.sprite.Sprite.__init__(self, self.groups)
        
        self.x = x * TILESIZE
        self.y = y * TILESIZE
        self.width = TILESIZE
        self.height = TILESIZE

        self.image = pygame.Surface([self.width, self.height])
        self.image = self.game.terrain_spritesheet.get_sprite(1926, 1480, self.width, self.height)

        self.rect = self.image.get_rect()
        self.rect.x = self.x
        self.rect.y = self.y

class Text():
    def __init__(self, game, content:str, size:int, bg_colour, init_colour, active_colour, center:tuple=(SCREEN_WIDTH/2, SCREEN_HEIGHT - 130)) -> None:
        self.game = game
        self.content = content
        self.current_idx = 0
        self.font = pygame.freetype.Font(self.game.font, size - self.game.font_size_offset)
        self.glow = pygame.freetype.Font("img/alagard.ttf", size + 2)
        self.font.origin = True  # Takes pos as the origin, instead of top-left corner
        self.font_height = self.font.get_sized_height()
        self.bg_colour = bg_colour
        self.init_colour = init_colour
        self.active_colour = active_colour

        self.M_ADV_X = 4  # 4 = 'Horizontal_advance_x'

        self.padding = 10  # Padding around the entire text
        
        # Get the base text rectangle, using the y property
        self.text_surf_rect = self.font.get_rect(self.content)
        self.baseline = self.text_surf_rect.y
        
        # Create a padded surface (original size + padding)
        padded_size = (
            self.text_surf_rect.width + self.padding * 2,
            self.text_surf_rect.height + self.padding * 2
        )
        self.text_surf = pygame.Surface(padded_size, pygame.SRCALPHA)
        
        # Adjust the text position within the padded surface
        self.text_pos_in_surf = (self.padding, self.padding + self.baseline)
        
        # Center the padded surface on screen
        self.text_surf_rect = self.text_surf.get_rect(center=center)
        
        # Calculate metrics (width)
        self.metrics = self.font.get_metrics(self.content)

    def draw_text(self) -> None:
        self.text_surf.fill(self.bg_colour)  # Clear with black background
        x = self.padding  # Start drawing text at padding offset
        
        # First pass: calculate positions and widths of all letters
        letter_positions = []
        letter_widths = []
        current_x = x
        for i, metric in enumerate(self.metrics):
            letter_positions.append(current_x)
            letter = self.content[i] if i < len(self.content) else " "
            letter_rect = self.font.get_rect(letter)
            letter_widths.append(letter_rect.width)
            current_x += metric[self.M_ADV_X]

        # Second pass: render the text
        for idx, (letter, metric) in enumerate(zip(self.content, self.metrics)):
            if idx == self.current_idx:
                # Calculate highlight rectangle with padding
                highlight_padding = 4  # Individual letter highlight padding
                highlight_rect = pygame.Rect(
                    letter_positions[idx] - highlight_padding,
                    self.padding + self.baseline - self.font_height - highlight_padding,
                    letter_widths[idx] + highlight_padding * 2,
                    self.font_height + highlight_padding * 2
                )
                
                # Draw the highlight background
                pygame.draw.rect(self.text_surf, BLUE, highlight_rect)
                
                # Draw the letter on top
                self.font.render_to(
                    self.text_surf, (letter_positions[idx], self.padding + self.baseline), letter, WHITE)
                
            elif idx < self.current_idx:
                self.font.render_to(self.text_surf, (x, self.padding + self.baseline), letter, self.active_colour)
            else:
                self.font.render_to(self.text_surf, (x, self.padding + self.baseline), letter, self.init_colour)
            
            x += metric[self.M_ADV_X]

        self.game.screen.blit(self.text_surf, self.text_surf_rect)

class HealthBar():
    def __init__(self, x:int, y:int, w:int, h:int, hp:float) -> None:
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        self.max_hp = 100
        self.hp = hp
    
    def draw(self, surface) -> None:
        # Calculate health ratio and draw rects
        ratio = self.hp / self.max_hp
        pygame.draw.rect(surface, (130, 130, 130), (self.x, self.y, self.w, self.h), 0)
        pygame.draw.rect(surface, BLUE, (self.x, self.y, self.w * ratio, self.h), 0)
        pygame.draw.rect(surface, BLACK, (self.x, self.y, self.w, self.h), 4)

class Map():
    def __init__(self, game, width: int, height: int) -> None:
        self.game = game
        self.width = width
        self.height = height

        self.centre_x = round(self.width/2)
        self.centre_y = round(self.height/2)

        self.map_data: list[list[str]]
        self.tilemap = []

    def generate_map(self, num_patches) -> None:
        self.map_data = [["." for _ in range(self.width)] for _ in range(self.height)] # Creates blank map
        self.generate_patch('B', num_patches, 1, 4)
        self.place_enemy(self.game.num_enemies)
        self.place_door()
        self.place_player()
        self.update_tilemap()

    def generate_patch(self, tile, num_patches: int, min_size: int, max_size: int) -> None:
        for _ in range(num_patches):
            # Picks random width and height within min and max size
            width = random.randint(min_size, max_size)
            height = random.randint(min_size, max_size)

            # Start x and y to prevent index errors (patches being generated outside of map)
            start_x = random.randint(1, self.width - width - 1)
            start_y = random.randint(1, self.height - height - 1)

            for i in range(height):
                for j in range(width):
                    self.map_data[start_y + i][start_x + j] = tile # Place tile at corresponding x and y

    def place_enemy(self, num_enemies: int) -> None:
        # For each enemy, try to place in an empty spot
        for _ in range(num_enemies):
            placed = False

            # Choose type randomly
            enemy_type = random.choices(["0", "1", "2"], self.game.enemy_type_probabilities)
            
            while placed == False:
                x = random.randint(1, self.width - 1)
                y = random.randint(1, self.height - 1)

                if self.map_data[y][x] == '.':
                    self.map_data[y][x] = enemy_type[0]
                    self.clear_around(x, y)  # Clear around enemy to prevent it getting stuck
                    placed = True
    
    def place_player(self) -> None:
        placed = False

        # Keep trying to place player
        while placed == False:
            x = random.randint(1, self.width - 1)
            y = random.randint(1, self.height - 1)

            if self.map_data[y][x] == '.':
                self.map_data[y][x] = 'P'
                self.clear_around(x, y)  # Clear around the player to prevent soft lock
                placed = True

    def place_door(self) -> None:
        x = self.centre_x
        y = 1
        self.map_data[y][x] = 'D'
    
    def clear_around(self, x, y) -> None:
        coordinates = [[y + 1, x - 1],[y + 1, x],[y + 1, x + 1],[y - 1,x - 1],[y - 1,x],[y - 1,x + 1],[y,x - 1],[y,x + 1]]

        # Clear a 3x3 around the desired coordinates
        for j, i in coordinates:
            try:
                if self.map_data[j][i] == 'B':
                    self.map_data[j][i] = '.'
            except:
                pass

    def remove_enemy(self, x: int, y: int) -> None:
        if self.map_data[y][x] == '0' or '1' or '2':  # Check if it's actually an enemy
            self.map_data[y][x] = '.'  # Replace enemy with empty space
            self.update_tilemap()

    def update_player(self, map_x:int, map_y:int, current_x:int, current_y:int) -> None:
        # Round player coordinates
        player_x = math.floor(current_x / TILESIZE) - 1
        player_y = math.floor(current_y / TILESIZE) - 1

        # Replace initial position on tilemap and update new position
        if self.map_data[player_y][player_x] != 'P':
            self.map_data[map_y][map_x] = '.'
            self.map_data[player_y][player_x] = 'P'
            self.update_tilemap()
    
    def update_tilemap(self) -> None:
        self.tilemap = []  # Clear previous tilemap
        frame = (self.width + 2) * 'B'
        self.tilemap.append(frame)
        for row in self.map_data:
            self.tilemap.append('B' + ''.join(row) + 'B')
        self.tilemap.append(frame)
        self.game.tilemap = self.tilemap

    def update_map_data_from_tilemap(self) -> None:
        self.map_data = []  # Reset map_data
        for row in self.tilemap[1:-1]:  # Skip first & last row (top & bottom border)
            self.map_data.append(list(row[1:-1]))  # Remove left & right borders

class Button:
    def __init__(self, x:int, y:int, width:int, height:int, foreground, background, content:str, fontsize:int, hover:bool=True) -> None:
        # Initialise
        self.font = pygame.font.Font(FONT, fontsize)
        self.content = content
        
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.hover = hover

        self.foreground = foreground
        self.background = background

        # Hover colour depends on whether the original colour is light or dark
        if pygame.Color(background).b > 0:
            self.hover_colour = pygame.Color(background) - pygame.Color((50,50,0))
        else:
            self.hover_colour = pygame.Color(background) + pygame.Color((0,0,100))

        self.image = pygame.Surface((self.width, self.height))
        self.image.fill(self.background)
        self.rect = self.image.get_rect()

        self.rect.centerx = self.x
        self.rect.centery = self.y

        self.text = self.font.render(self.content, True, self.foreground)
        self.text_rect = self.text.get_rect(center=(self.width/2, self.height/2))
        self.image.blit(self.text, self.text_rect)

    def is_pressed(self, pos, pressed):
        if self.rect.collidepoint(pos):
            if pressed[0]:
                # Play click sound and return true for click
                pygame.mixer.Sound.play(click_sound)
                return True
            if self.hover:
                # Change to hover colour
                self.image.fill(self.hover_colour)
        else:
            # Normal colour
            self.image.fill(self.background)

        # Render text and background
        self.text = self.font.render(self.content, True, self.foreground)
        self.text_rect = self.text.get_rect(center=(self.width/2, self.height/2))
        self.image.blit(self.text, self.text_rect)
        return False # Return false if no click


RedPanda_animations_dict = {
    'left':[[0,0], [64,0], [128,0]],
    'right':[[0,64], [64,64], [128,64]],
}

Ghost_animations_dict = {
    'left':[[192,0], [256,0], [320,0]],
    'right':[[192,64], [256,64], [320,64]],
}

Bunny_animations_dict = {
    'left':[[384,0], [448,0], [516,0]],
    'right':[[384,64], [448,64], [516,64]],
}

base_enemy_type_probabilities = [0.5, 0.4, 0.1]
base_enemy_typing_timer = [0.3, 0.2, 0.1]

Bunny = ['Bunny', Bunny_animations_dict, (256, 128, 128, 192), base_enemy_typing_timer[0]]
RedPanda = ['Red Panda', RedPanda_animations_dict, (0, 128, 128, 192), base_enemy_typing_timer[1]]
Ghost = ['Ghost', Ghost_animations_dict, (128, 128, 128, 192), base_enemy_typing_timer[2]]

enemy_type_list = [Bunny, RedPanda, Ghost]