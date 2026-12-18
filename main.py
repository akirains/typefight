import sys, pygame, math, ast
from typefight.src.config import *
from typefight.src.sprites import *

class Game:
	def __init__(self):
		# Initialise
		pygame.init()
		self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
		pygame.display.set_caption('TypeFight')
		self.clock = pygame.time.Clock()
		self.running = True
		self.in_battle = False
		self.caps_lock_on = False
		self.current_enemy = None
		self.battle_text = None
		self.level_complete = False
		self.door_sound_played = False
		self.avg_cps = 0
		self.max_hp = 100
		self.hp = 100
		self.font_size_offset = 0

		# Spritesheets
		self.character_spritesheet = Spritesheet('img/character.png')
		self.terrain_spritesheet = Spritesheet('img/terrain.png')
		self.enemy_spritesheet = Spritesheet('img/enemy.png')

		try:
			# Try to read settings file
			with open("settings.txt", "r") as settings:
				self.settingslist = settings.readlines()
		except:
			# Initalise settings
			self.name = ''
			self.flash_allowed = True
			self.font = FONT
			self.avg_battle_timer = 0.29
			self.font_size_offset = 0
			self.highest_cps = 0
			self.reset_level()
			self.save_settings()
		else:
			# Read settings file and load settings
			try:
				with open("settings.txt", "r") as settings:
					lines = settings.readlines()

					# Minimum 12 settings (tilemap is 13th)
					if len(lines) >= 12:
						self.settingslist = lines
						self.name = str(self.settingslist[0].strip())
						self.avg_battle_timer = float(self.settingslist[1].strip())

						flash_allowed_str = self.settingslist[2].strip().lower()
						self.flash_allowed = flash_allowed_str == "true"
						font = self.settingslist[3].strip()
						if font == "D":
							self.font = FONT
						elif font == "A":
							self.font = ALT_FONT
						self.highest_cps = float(self.settingslist[4].strip())
						self.level = int(self.settingslist[5].strip())
						self.mapsize = int(self.settingslist[6].strip())
						self.num_enemies = int(self.settingslist[7].strip())
						self.num_patches = int(self.settingslist[8].strip())
						
						# Safely parse enemy type probabilities as a list
						try:
							enemy_type_probabilities = ast.literal_eval(self.settingslist[9].strip())
							if isinstance(enemy_type_probabilities, list):
								self.enemy_type_probabilities = enemy_type_probabilities
						except (SyntaxError, ValueError):
							self.enemy_type_probabilities = []  # Fallback in case of error

						enemy_type_list[0][3] = float(self.settingslist[10].strip())
						enemy_type_list[1][3] = float(self.settingslist[11].strip())
						enemy_type_list[2][3] = float(self.settingslist[12].strip())
	
						try:
							tilemap_str = self.settingslist[13].strip()
							self.tilemap = ast.literal_eval(tilemap_str)
							self.map = Map(self, self.mapsize, self.mapsize)
							self.map.tilemap = self.tilemap
							self.map.update_map_data_from_tilemap()
						except:
							pass
						
						# Offset for the accessible font
						if self.font == FONT:
							self.font_size_offset = 0
						else:
							self.font_size_offset = 7

			# If there aren't the correct amount, or any other errors, initialise default settings
			except:
				self.flash_allowed = True
				self.font = FONT
				self.avg_battle_timer = 0.29
				self.font_size_offset = 0
				self.highest_cps = 0
				self.reset_level()
				self.save_settings()

	def createTilemap(self):
		# Check if tilemap already exists or if the level is complete
		if hasattr(self, 'tilemap') == False or self.level_complete:
			self.map = Map(self, self.mapsize, self.mapsize)
			self.map.generate_map(self.num_patches)
			self.tilemap = self.map.tilemap
			self.save_settings()
			self.level_complete = False
			self.door_sound_played = False

		# Spawn all sprites according to tilemap
		for i, row in enumerate(self.tilemap):
			for j, column in enumerate(row):
				Ground(self, j, i)
				if column == "B":
					Block(self, j, i)
				if column == "P":
					Player(self, j, i)
					self.player_x = j * TILESIZE
					self.player_y = i * TILESIZE
				if column == "0":
					Enemy(self, j, i, enemy_type_list[0])
				if column == "1":
					Enemy(self, j, i, enemy_type_list[1])
				if column == "2":
					Enemy(self, j, i, enemy_type_list[2])
				if column == "D":
					Door(self, j, i)
	
	def centerCamera(self):		
		# Calculate the offset needed to center the player on screen
		offset_x = SCREEN_WIDTH // 2 - self.player_x
		offset_y = SCREEN_HEIGHT // 2 - self.player_y
		
		# Apply this offset to all sprites
		for sprite in self.all_sprites:
			sprite.rect.x += offset_x
			sprite.rect.y += offset_y
		
	def new(self):
		# New game starts, initialise sprites and create tilemap
		self.playing = True

		self.all_sprites = pygame.sprite.LayeredUpdates()
		self.player = pygame.sprite.LayeredUpdates()
		self.blocks = pygame.sprite.LayeredUpdates()
		self.door = pygame.sprite.LayeredUpdates()
		self.enemies = pygame.sprite.LayeredUpdates()

		self.createTilemap()
		self.centerCamera()

	def events(self):
		# Game loops events
		for event in pygame.event.get():
			# Exit all loops and quit modules
			if event.type == pygame.QUIT:
				self.save_settings()
				self.playing = False
				self.running = False
				pygame.quit()
				sys.exit()
			
			# Typing event
			if event.type == pygame.KEYDOWN:
				if event.key == pygame.K_ESCAPE and self.in_battle == False:
					# Pause game
					self.map.update_player(self.player_map_x, self.player_map_y, self.player_x, self.player_y)
					self.save_settings()
					self.menu_screen()

				if self.in_battle:
					if event.key == pygame.K_BACKSPACE:
						if self.flash_allowed:
							# Activate sound and red flash effect if backspace is pressed
							other_channel.play(wrong_sound)
							self.flash_colour = RED
							self.enemy_hit_flash = 10  # Frames to flash

					elif event.key == pygame.K_CAPSLOCK:
						self.caps_lock_on = not self.caps_lock_on   # Change caps lock state 

					else:
						input_text = event.unicode

						if self.battle_text.current_idx == 0 and event.key in allowed_keys:
							# Start battle timer
							pygame.time.set_timer(28, self.timer_speed)
							self.typing_start_time = pygame.time.get_ticks()

						typing_end_time = pygame.time.get_ticks()
						total_typing_time = (typing_end_time - self.typing_start_time) / 1000 # Get total time and convert to seconds

						if total_typing_time > 0:
							# Get average cps
							avg_cps = round(1 / (total_typing_time / (self.battle_text.current_idx + 1)), 2)
							self.avg_cps = avg_cps

						if input_text == self.battle_text.content[self.battle_text.current_idx]:
							self.battle_text.current_idx += 1
							if self.flash_allowed:
								# Activate damage sound and blue flash effect when correct key is pressed
								other_channel.play(damage_sound)
								self.flash_colour = BLUE
								self.enemy_hit_flash = 10  # Frames to flash

							if self.battle_text.current_idx >= len(self.battle_text.content):
								# End battle when text is complete
								other_channel.play(death_sound) # Play enemy death sound
								self.highest_cps = max(avg_cps, self.highest_cps)
								self.end_battle()
						else:
							if self.flash_allowed and event.key != pygame.K_RSHIFT and event.key != pygame.K_LSHIFT:
								# Activate sound and red flash effect when wrong key is pressed
								other_channel.play(wrong_sound)
								self.flash_colour = RED
								self.enemy_hit_flash = 10  # Frames to flash

			# Timer tick
			if event.type == 28:
				self.battle_timer()

	def update(self):
		# Game loop updates - updates every sprite
		self.all_sprites.update()

	def draw(self, start_time):
		# Game loop draw - draws all sprites onto screen
		self.screen.fill(BLACK)
		self.all_sprites.draw(self.screen)

		# Text
		cps_surface = pygame.Surface((170, 75), pygame.SRCALPHA)
		cps_surface.fill((0, 0, 0, 100))
		cps_rect = cps_surface.get_rect(center=(100, 50))
		cps_text = pygame.font.Font(FONT, 20).render(f'highest CPS: {self.highest_cps}', True, WHITE)
		cps_text_rect = cps_text.get_rect(center=(85, 60))

		name_text = pygame.font.Font(FONT, 28).render(f'{self.name}', True, WHITE)
		name_text_rect = name_text.get_rect()
		name_text_rect.topleft = (cps_text_rect.left + 15, cps_text_rect.left + 15)

		lvl_surface = pygame.Surface((40, 40), pygame.SRCALPHA)
		lvl_surface.fill((0, 0, 0, 100))
		lvl_rect = lvl_surface.get_rect(center=(SCREEN_WIDTH/2, 40))
		lvl_text = pygame.font.Font(FONT, 35).render(f'{self.level}', True, WHITE)
		lvl_text_rect = lvl_text.get_rect(center=(40/2, 40/2))
		
		# Battle draw
		self.battle_draw()

		# Draw everything to the screen
		cps_surface.blit(cps_text, cps_text_rect)
		self.screen.blit(cps_surface, cps_rect)
		self.screen.blit(name_text, name_text_rect)
		lvl_surface.blit(lvl_text, lvl_text_rect)
		self.screen.blit(lvl_surface, lvl_rect)

		if self.not_moved:
			tip_text = 'Use WASD or Arrows to move, ESCAPE to pause or go to settings.'
			tip = pygame.font.Font(FONT, 20).render(tip_text, True, WHITE)
			tip_rect = tip.get_rect(center=(SCREEN_WIDTH/2, SCREEN_HEIGHT/4))
			self.screen.blit(tip, tip_rect)
		elif not self.enemies and self.level == 1:
			tip_text = 'Advance to the next room through the blue door.'
			tip = pygame.font.Font(FONT, 20).render(tip_text, True, WHITE)
			tip_rect = tip.get_rect(center=(SCREEN_WIDTH/2, SCREEN_HEIGHT/4))
			self.screen.blit(tip, tip_rect)

		self.fade_in(start_time, 10, BLACK)

		self.clock.tick(FPS)
		pygame.display.update()

	def battle_draw(self):
		# Check if in battle
		if self.in_battle and self.current_enemy:
			# Create semi-transparent overlay
			overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
			overlay.fill((0, 0, 0, 150))  # Black with 75% opacity
			self.screen.blit(overlay, (0, 0))
		
			# Get battle sprite from spritesheet using stored coordinates
			x, y, width, height = self.current_enemy.battle_sprite_info
			battle_sprite = self.enemy_spritesheet.get_sprite(x, y, width, height)

			# Calculate pulsing effect (size oscillates between 95% and 105%)
			health_ratio = self.hp / 100
			pulse_speed = 0.0001 + (0.0005 * (1 - health_ratio))  # Faster pulse when low health
			pulse_factor = 1 + (0.05 * health_ratio) * math.sin(pygame.time.get_ticks() * pulse_speed)
			
			battle_duration = pygame.time.get_ticks() - self.battle_start_time
			if battle_duration < 500:  # First 0.5 seconds
				# Scale from 0 to normal size
				entrance_scale = min(1.0, battle_duration / 500)
				scaled_width = int(200 * entrance_scale * pulse_factor)
				scaled_height = int(200 * entrance_scale * pulse_factor)

			# Apply scaling with pulse effect
			scaled_width = int(width * 3 * pulse_factor)
			scaled_height = int(height * 3 * pulse_factor)
			scaled_sprite = pygame.transform.scale(battle_sprite, (scaled_width, scaled_height))

			# Position the sprite
			sprite_rect = scaled_sprite.get_rect()
			sprite_rect.centerx = SCREEN_WIDTH*(3/4)
			sprite_rect.centery = SCREEN_HEIGHT // 3

			# Apply flash effect if active 
			if hasattr(self, 'enemy_hit_flash') and self.enemy_hit_flash > 0:
				# Full screen flash effect
				# Create a full-screen overlay
				flash_overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
				
				# Calculate flash intensity (fades out over the flash duration)
				flash_alpha = min(200, self.enemy_hit_flash * 25)  # Goes from 200 to 0
				
				# Flash according to input
				if self.flash_colour == BLUE:
					flash_overlay.fill((100, 100, 200, flash_alpha))
				elif self.flash_colour == RED:
					flash_overlay.fill((100, 0, 20, flash_alpha))
				self.screen.blit(flash_overlay, (0, 0))
				
				self.enemy_hit_flash -= 1

				shake_offset = (random.randint(-5, 5), random.randint(-5, 5))
				sprite_rect.x += shake_offset[0]
				sprite_rect.y += shake_offset[1]

				# Random offset for shake effect
				shake_x = random.randint(-5, 5) * (self.enemy_hit_flash / 8)
				shake_y = random.randint(-5, 5) * (self.enemy_hit_flash / 8)
				
				# Draw everything to a temporary surface
				temp_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
				temp_surface.blit(self.screen, (0, 0))
				
				# Clear screen and redraw with offset
				self.screen.fill(BLACK)
				self.screen.blit(temp_surface, (shake_x, shake_y))

			self.screen.blit(scaled_sprite, sprite_rect)

			# Add enemy name text
			enemy_name = pygame.font.Font(FONT, 28).render(self.current_enemy.name, True, WHITE)
			name_rect = enemy_name.get_rect()
			name_rect.midtop = (sprite_rect.centerx, sprite_rect.bottom + 10)
			self.screen.blit(enemy_name, name_rect)

			# Draw battle text
			self.battle_text.draw_text()

			# Draw health bar (timer)
			health_bar = HealthBar(SCREEN_WIDTH/2 - 95, SCREEN_HEIGHT - 100, 200, 25, self.hp)
			health_bar.draw(self.screen)

			# Caps lock warning
			caps_lock = pygame.font.Font(FONT, 20).render(f"{'Caps Lock ON' if self.caps_lock_on else ''}", True, WHITE)
			caps_lock_rect = caps_lock.get_rect(center=(SCREEN_WIDTH/2, SCREEN_HEIGHT - 165))
			self.screen.blit(caps_lock, caps_lock_rect)

			# Create and apply red overlay - should be more visible at low health
			# Using a non-linear formula for more dramatic effect at low health
			red_alpha = int(40 * (1 - health_ratio)**2)  # Quadratic for more dramatic effect
			red_overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
			red_overlay.fill((255, 0, 0, red_alpha))
			self.screen.blit(red_overlay, (0, 0))

		if self.in_battle or (hasattr(self, 'battle_end_time') and pygame.time.get_ticks() - self.battle_end_time < 2000):  # Display for 3 seconds post-battle
			avg_cps_text = pygame.font.Font(FONT, 26).render(f'Average CPS: {self.avg_cps}', True, WHITE)
			avg_cps_text_rect = avg_cps_text.get_rect(center=(SCREEN_WIDTH/2, SCREEN_HEIGHT - 200))
			self.screen.blit(avg_cps_text, avg_cps_text_rect)

	def main(self):
		# Initialise start time and movement marker
		start_time = pygame.time.get_ticks()
		self.not_moved = True

		# Play game music
		pygame.mixer.music.load("img/dungeon.mp3")
		pygame.mixer.music.play(loops=-1,fade_ms=2000)

		# Game loop
		while self.playing:
			self.events()
			self.update()
			self.draw(start_time)

	def game_over(self):
		# Play gameover music
		pygame.mixer.music.load("img/gameover.mp3")
		pygame.mixer.music.play(loops=-1,fade_ms=2000)
		
		# Text and buttons
		text = pygame.font.Font(FONT, 42).render('Game Over', True, WHITE)
		text_rect = text.get_rect(center=(SCREEN_WIDTH/2, SCREEN_HEIGHT/4))
		highscore = pygame.font.Font(FONT, 32).render(f'Highest CPS: {self.highest_cps}', True, WHITE)
		highscore_rect = highscore.get_rect(center=(SCREEN_WIDTH/2, SCREEN_HEIGHT/4 + 150))

		restart_button = Button(SCREEN_WIDTH/2, SCREEN_HEIGHT/2 + 40, 200, 50, WHITE, BLACK, 'Restart', 32)
		menu_button = Button(SCREEN_WIDTH/2, SCREEN_HEIGHT/2 + 100, 200, 50, WHITE, BLACK, 'Menu', 32)
		exit_button = Button(SCREEN_WIDTH/2, SCREEN_HEIGHT/2 + 160, 200, 50, WHITE, BLACK, 'Exit', 32)

		self.reset_level()

		while self.running:
			for event in pygame.event.get():
				if event.type == pygame.QUIT:
					self.playing = False
					self.running = False
					pygame.quit()
					sys.exit()

			mouse_pos = pygame.mouse.get_pos()
			mouse_pressed = pygame.mouse.get_pressed()

			if restart_button.is_pressed(mouse_pos, mouse_pressed):
				self.new()
				self.main()

			if menu_button.is_pressed(mouse_pos, mouse_pressed):
				self.menu_screen()
			
			if exit_button.is_pressed(mouse_pos, mouse_pressed):
				self.playing = False
				self.running = False
				pygame.quit()
				sys.exit()

			self.screen.fill(BLACK)
			self.screen.blit(text, text_rect)
			self.screen.blit(highscore, highscore_rect)
			self.screen.blit(restart_button.image, restart_button.rect)
			self.screen.blit(menu_button.image, menu_button.rect)
			self.screen.blit(exit_button.image, exit_button.rect)
			self.clock.tick(FPS)
			pygame.display.update()

	def intro_scene(self):
		self.intro = True

		# Only play intro if player name is not set
		if self.name == '':
			# Text
			caption = pygame.font.Font(FONT, 24).render('Type this:', True, GREY)
			caption_rect = caption.get_rect(center=(SCREEN_WIDTH/2, SCREEN_HEIGHT/2 - 60))
			text1 = Text(self, 'The hero enters the dungeon.', 24, WHITE, GLOWBLUE, BLACK, (SCREEN_WIDTH/2, SCREEN_HEIGHT/2))

			# Initalise variables
			text1_finished = False
			typing_start_time = 0
			start_time = 0

			# Activate sound
			other_channel.play(intro_sound)
			
			while self.intro:
				for event in pygame.event.get():
					if event.type == pygame.QUIT:
						self.playing = False
						self.running = False
						pygame.quit()
						sys.exit()
					if text1_finished == False and event.type == pygame.KEYDOWN:
						input_text = event.unicode

						if text1.current_idx == 0 and event.key in allowed_keys:
							typing_start_time = pygame.time.get_ticks()

						if input_text == text1.content[text1.current_idx]:
							text1.current_idx += 1
							if text1.current_idx >= len(text1.content):
								text1_finished = True

								end_time = pygame.time.get_ticks()
								total_time = (end_time - typing_start_time) / 1000 # Get total time and convert to seconds

								self.avg_battle_timer = round(total_time / (text1.current_idx + 1), 2)
								fade_start_time = pygame.time.get_ticks()

				self.screen.fill(WHITE)
				
				duration = pygame.time.get_ticks() - start_time

				# Wait 4.2 seconds before fading in
				if duration >= 4200:
					text1.draw_text()
					self.screen.blit(caption, caption_rect)
					
					self.fade_in(start_time + 4200, 4)
					
					# Go to battle after fade out is finished
					if text1_finished and self.fade_out(fade_start_time, 10):
						self.intro_battle()

				self.clock.tick(FPS)
				pygame.display.update()	

	def intro_battle(self):
		self.all_sprites = pygame.sprite.LayeredUpdates()
		self.enemies = pygame.sprite.LayeredUpdates()
		self.hp = 100
		self.in_battle = True
		battle_complete = False
		self.current_enemy = Enemy(self, 0, 0, enemy_type_list[1])

		self.battle_text = Text(self, 'Type this before the timer runs out!', 30, BLACK, GLOWBLUE, WHITE)
		timer_per_char = 0.5

		self.timer_speed = int(max(timer_per_char * len(self.battle_text.content), 1)) # Multiply timer per character by number of characters
		self.battle_start_time = pygame.time.get_ticks()
		self.typing_start_time = 0

		while self.in_battle:
			for event in pygame.event.get():
				if event.type == pygame.QUIT:
					self.playing = False
					self.running = False
					pygame.quit()
					sys.exit()
				
				if event.type == pygame.KEYDOWN:
					if event.key == pygame.K_ESCAPE and self.in_battle == False:
						#self.playing = False
						self.map.update_player(self.player_map_x, self.player_map_y, self.player_x, self.player_y)
						self.save_settings()
						self.menu_screen()
					if self.in_battle and battle_complete == False:
						if event.key == pygame.K_BACKSPACE:
							pass
							# flash effect?
						elif event.key == pygame.K_CAPSLOCK:
							self.caps_lock_on = not self.caps_lock_on
						else:
							input_text = event.unicode

							if self.battle_text.current_idx == 0 and event.key in allowed_keys:
								pygame.time.set_timer(28, self.timer_speed)  # Start battle timer
								self.typing_start_time = pygame.time.get_ticks()

							typing_end_time = pygame.time.get_ticks()
							total_typing_time = (typing_end_time - self.typing_start_time) / 1000 # Get total time and convert to seconds

							if total_typing_time > 0:
								avg_cps = round(1 / (total_typing_time / (self.battle_text.current_idx + 1)), 2)
								self.avg_cps = avg_cps

							if input_text == self.battle_text.content[self.battle_text.current_idx]:
								self.battle_text.current_idx += 1
								if self.battle_text.current_idx >= len(self.battle_text.content):
									self.current_enemy.kill()
									self.current_enemy = None
									self.battle_text = None
									pygame.time.set_timer(28, 0) # End battle timer
									start_fade = pygame.time.get_ticks()
									battle_complete = True

				if event.type == 28:
					self.hp = max(self.hp - 0.1, 0)
					if self.hp <= 0:
						pygame.time.set_timer(28, 0) # End battle timer
						self.intro_battle()

			self.battle_draw()
			self.fade_in(self.battle_start_time, 10)	

			if battle_complete:
				if self.fade_out(start_fade, 10, BLACK):
					self.in_battle = False
					self.name_scene()
			self.clock.tick(FPS)
			pygame.display.update()	

	def name_scene(self):
		# Text and button(s)
		caption_text = "It's the hero! Hero, tell us your name!"
		subcaption = pygame.font.Font(FONT, 18).render("ENTER when complete", True, GREY)
		subcaption_rect = subcaption.get_rect(center=(SCREEN_WIDTH/2, SCREEN_HEIGHT/4 + 50))
		text = Text(self, 'The hero replied, "Of course."', 30, BLACK, GLOWBLUE, WHITE, (SCREEN_WIDTH/2, SCREEN_HEIGHT/2))

		yes_button = Button(SCREEN_WIDTH/2, SCREEN_HEIGHT/2 + 60, 90, 40, BLACK, WHITE, 'Yes', 24)
		
		# Initialise variables
		name_entered = False
		enter = False
		input_colour = GREY
		input_name = 'Type your name'
		warning = ''
		fade_out_time = None
		text_finished = False
		start_time = pygame.time.get_ticks()
		
		while self.intro:
			# Event loop
			for event in pygame.event.get():
				if event.type == pygame.QUIT:
					self.playing = False
					self.running = False
					pygame.quit()
					sys.exit()

				# Input event
				if event.type == pygame.KEYDOWN:
					if name_entered == False:
						enter = False
						caption_text = "It's the hero! Hero, tell us your name!"
						if input_name == 'Type your name':
							input_name = ''
						input_colour = WHITE
						input = event.unicode
						if len(input_name) < 11:
							warning = ''

							if event.key in allowed_keys:  # Make sure input is allowed
								input_name += input.upper()

							elif event.key == pygame.K_RETURN:  
								# Double check - Make user confirm
								caption_text = "Are you sure?"
								enter = True

						else:  # Limit name length
							warning = 'Name must be 10 characters or less'

						# Backspace
						if len(input_name) > 0 and event.key == pygame.K_BACKSPACE:
							input_name = input_name[:-1]

					# Allow input for the second text after the name is entered
					elif elapsed_time >= 2000 and text_finished == False:
						input = event.unicode
						if input == text.content[text.current_idx]:
							text.current_idx += 1
							if text.current_idx >= len(text.content):
								text_finished = True

			self.screen.fill(BLACK)

			if enter:  # Check clicks
				mouse_pos = pygame.mouse.get_pos()
				mouse_pressed = pygame.mouse.get_pressed()

				if yes_button.is_pressed(mouse_pos, mouse_pressed):
					# Confirm name
					caption_text = "Ah, of course!"
					self.name = input_name
					start_time = pygame.time.get_ticks()
					name_entered = True
					enter = False

				self.screen.blit(yes_button.image, yes_button.rect)
			
			# Texts that are variable
			input_text = pygame.font.Font(FONT, 30).render(input_name, True, input_colour)
			input_rect = input_text.get_rect(center=(SCREEN_WIDTH/2, SCREEN_HEIGHT/2))

			caption = pygame.font.Font(FONT, 28).render(caption_text, True, WHITE)
			caption_rect = caption.get_rect(center=(SCREEN_WIDTH/2, SCREEN_HEIGHT/4 + 10))

			warning_text = pygame.font.Font(FONT, 20).render(warning, True, RED)
			warning_rect = warning_text.get_rect(center=(SCREEN_WIDTH/2, SCREEN_HEIGHT/2 + 30))

			self.screen.blit(caption, caption_rect)

			if name_entered == False:
				# Display certain texts only for the first part of the scene
				self.screen.blit(input_text, input_rect)
				self.screen.blit(subcaption, subcaption_rect)
				self.screen.blit(warning_text, warning_rect)
				self.fade_in(start_time, 10, BLACK)

			else:
				elapsed_time = pygame.time.get_ticks() - start_time

				if elapsed_time >= 2000:  # Wait for 2 seconds before switching text
					caption_text = "Please help us fight the monsters!"
				
				if elapsed_time >= 3000:  # Wait 1 more second
					text.draw_text()

			if text_finished:
				if fade_out_time is None:  # Assign it once when the duration threshold is hit
					fade_out_time = pygame.time.get_ticks()

				if self.fade_out(fade_out_time, 10, BLACK):  # Fade out
					self.intro = False
					self.intro_cutscene()

			self.clock.tick(FPS)
			pygame.display.update()	

	def intro_cutscene(self):
		# Initalise time, animation, and variables
		start_time = pygame.time.get_ticks()
		playing = True
		frames = [pygame.image.load(f"img/introscene_{i}.png") for i in range(2)]
		frame_index = 0
		fade_out_time = None

		while playing:
			# Event loop
			for event in pygame.event.get():
				if event.type == pygame.QUIT:
					self.playing = False
					self.running = False
					pygame.quit()
					sys.exit()

			duration = pygame.time.get_ticks() - start_time

			self.screen.blit(frames[frame_index], (0,0))

			frame_index = (frame_index + 1) % len(frames)

			self.fade_in(start_time, 12, BLACK)

			if duration > 8000:
				if fade_out_time is None:  # Assign it once when the duration threshold is hit
					fade_out_time = pygame.time.get_ticks()

				if self.fade_out(fade_out_time, 12, BLACK):  # Fade out
					playing = False
					self.new()
					self.main()

			self.clock.tick(1)
			pygame.display.update()	

	def menu_screen(self):
		pygame.time.delay(100) # Allow time to prevent accidental inputs
		intro = True

		# Play menu music
		pygame.mixer.music.load("img/menu.mp3")
		pygame.mixer.music.play(loops=-1,fade_ms=2000)

		# Text and Buttons
		title = pygame.font.Font(FONT, 60).render('TypeFight', True, WHITE)
		title_rect = title.get_rect(center=(SCREEN_WIDTH/2, 200))

		continue_button = Button(SCREEN_WIDTH/2, SCREEN_HEIGHT/2 - 60, 150, 50, BLACK, WHITE, 'Continue', 32)
		new_button = Button(SCREEN_WIDTH/2, SCREEN_HEIGHT/2, 150, 50, BLACK, WHITE, 'New Run', 32)
		settings_button = Button(SCREEN_WIDTH/2, SCREEN_HEIGHT/2 + 60, 150, 50, BLACK, WHITE, 'Settings', 32)
		quit_button = Button(SCREEN_WIDTH/2, SCREEN_HEIGHT/2 + 120, 150, 50, BLACK, WHITE, 'Quit', 32)

		while intro:
			# Event loop
			for event in pygame.event.get():
				if event.type == pygame.QUIT:
					intro = False
					self.playing = False
					self.running = False
					pygame.quit()
					sys.exit()

			mouse_pos = pygame.mouse.get_pos()
			mouse_pressed = pygame.mouse.get_pressed()

			# Check button clicks
			if new_button.is_pressed(mouse_pos, mouse_pressed):
				intro = False
				self.reset_level()
				self.new()
				self.main()

			if settings_button.is_pressed(mouse_pos, mouse_pressed):
				self.settings()

			if quit_button.is_pressed(mouse_pos, mouse_pressed):
				intro = False
				self.playing = False
				self.running = False
				pygame.quit()
				sys.exit()

			self.screen.fill(BLACK)

			# Only show 'Continue' button if there is a current level
			if hasattr(self, 'tilemap'):
				if continue_button.is_pressed(mouse_pos, mouse_pressed):
					intro = False
					self.new()
					self.main()
				self.screen.blit(continue_button.image, continue_button.rect)

			# Draw everything to the screen
			self.screen.blit(title, title_rect)
			self.screen.blit(new_button.image, new_button.rect)
			self.screen.blit(settings_button.image, settings_button.rect)
			self.screen.blit(quit_button.image, quit_button.rect)
			self.clock.tick(FPS)
			pygame.display.update()

	def settings(self):
		pygame.time.delay(100)  # Allow time to prevent accidental inputs

		# Text and Buttons
		title = pygame.font.Font(FONT, 60).render('Settings', True, WHITE)
		title_rect = title.get_rect(center=(SCREEN_WIDTH/2, 100))

		typingspeed_button = Button(SCREEN_WIDTH/2, SCREEN_HEIGHT/2 - 30, 400, 50, BLACK, WHITE, 'Change difficulty', 32)
		back_button = Button(100, SCREEN_HEIGHT - 50, 120, 50, BLACK, WHITE, 'Back', 32)
		reset_button = Button(SCREEN_WIDTH/2, SCREEN_HEIGHT/2 + 150, 400, 50, BLACK, WHITE, 'Reset to default', 32)

		while self.running:
			# Event loop
			for event in pygame.event.get():
				if event.type == pygame.QUIT:
					self.save_settings()
					self.running = False
					pygame.quit()
					sys.exit()

			mouse_pos = pygame.mouse.get_pos()
			mouse_pressed = pygame.mouse.get_pressed()

			# Update button texts
			if self.flash_allowed:
				flash_text = 'Turn flash effects off'
			else:
				flash_text = 'Turn flash effects on'

			if self.font == ALT_FONT:
				font_text = "Default font"
			else:
				font_text = "Accessible font"

			# Buttons with variable text
			flash_button = Button(SCREEN_WIDTH/2, SCREEN_HEIGHT/2 + 30, 400, 50, BLACK, WHITE, flash_text, 32)
			font_button = Button(SCREEN_WIDTH/2, SCREEN_HEIGHT/2 + 90, 400, 50, BLACK, WHITE, font_text, 32)

			# Check for button clicks
			if typingspeed_button.is_pressed(mouse_pos, mouse_pressed):
				self.typing_test()
			
			if flash_button.is_pressed(mouse_pos, mouse_pressed):
				if self.flash_allowed:
					self.flash_allowed = False
				else:
					self.flash_allowed = True
				pygame.time.delay(100)

			if font_button.is_pressed(mouse_pos, mouse_pressed):
				if self.font == ALT_FONT:
					self.font = FONT
					self.font_size_offset = 0
				else:
					self.font = ALT_FONT
					self.font_size_offset = 7
				pygame.time.delay(100)

			if back_button.is_pressed(mouse_pos, mouse_pressed):
				self.save_settings()
				return
			
			if reset_button.is_pressed(mouse_pos, mouse_pressed):
				self.flash_allowed = True
				self.font = FONT
				self.avg_battle_timer = 0.29
				self.font_size_offset = 0

			# Draw everything to the screen
			self.screen.fill(BLACK)
			self.screen.blit(title, title_rect)
			self.screen.blit(typingspeed_button.image, typingspeed_button.rect)
			self.screen.blit(font_button.image, font_button.rect)
			self.screen.blit(flash_button.image, flash_button.rect)
			self.screen.blit(back_button.image, back_button.rect)
			self.screen.blit(reset_button.image, reset_button.rect)
			self.clock.tick(FPS)
			pygame.display.update()

	def typing_test(self):
		pygame.time.delay(100)  # Allow time to prevent accidental inputs

		# Text and buttons
		warning = pygame.font.Font(FONT, 30).render('WARNING: Changing your difficulty will reset the current run!', True, RED)
		warning_rect = warning.get_rect(center=(SCREEN_WIDTH/2, SCREEN_HEIGHT/4))
		subtitle = pygame.font.Font(FONT, 24).render('Type this:', True, WHITE)
		subtitle_rect = subtitle.get_rect(center=(SCREEN_WIDTH/2, SCREEN_HEIGHT/2 - 60))

		test_phrase = 'The quick brown fox jumps over the lazy dog. Amazingly few discotheques provide jukeboxes!'
		test_text = Text(self, test_phrase, 24, WHITE, GLOWBLUE, BLACK, (SCREEN_WIDTH/2, SCREEN_HEIGHT/2))

		back_button = Button(100, SCREEN_HEIGHT - 50, 120, 50, BLACK, WHITE, 'Back', 32)
		restart_button = Button(SCREEN_WIDTH/2 - 40, SCREEN_HEIGHT/2 + 100, 120, 50, BLACK, WHITE, 'Restart', 26)
		reset_button = Button(SCREEN_WIDTH/2 + 150, SCREEN_HEIGHT/2 + 100, 220, 50, BLACK, WHITE, 'Reset to default', 26)

		# Initalise variables
		test_finished = False
		notif_text = ''
		avg_cps = 0
		save_colour = GREY
		notif_start_time = 0
		
		while self.running:
			# Event loop
			for event in pygame.event.get():
				if event.type == pygame.QUIT:
					self.playing = False
					self.running = False
					pygame.quit()
					sys.exit()

				# Input events
				if test_finished == False and event.type == pygame.KEYDOWN:
					input_text = event.unicode

					if test_text.current_idx == 0:
						start_time = pygame.time.get_ticks()

					end_time = pygame.time.get_ticks()
					total_time = (end_time - start_time) / 1000 # Get total time and convert to seconds

					if total_time > 0:
						avg_cps = round(1 / (total_time / (test_text.current_idx + 1)), 2)  # Calculate average cps

					# Update current idx, same as battle
					if input_text == test_text.content[test_text.current_idx]:
						test_text.current_idx += 1
						if test_text.current_idx >= len(test_phrase):
							test_finished = True
			
			mouse_pos = pygame.mouse.get_pos()
			mouse_pressed = pygame.mouse.get_pressed()

			save_button = Button(SCREEN_WIDTH/2 - 180, SCREEN_HEIGHT/2 + 100, 120, 50, BLACK, save_colour, 'Save', 26)

			# Allow Save button to be pressed only if the test is finished
			if test_finished:
				save_colour = WHITE
				save_button.hover = True
			else:
				save_colour = GREY
				save_button.hover = False

			# Check button clicks
			if back_button.is_pressed(mouse_pos, mouse_pressed):
				pygame.time.delay(100)
				return
			
			if save_button.is_pressed(mouse_pos, mouse_pressed):
				if test_finished:
					self.avg_battle_timer = round(total_time / (test_text.current_idx + 1), 2)
					self.reset_level()
					self.save_settings()
					notif_text = 'Saved!'
					notif_start_time = pygame.time.get_ticks()

			if restart_button.is_pressed(mouse_pos, mouse_pressed):
				test_finished = False
				test_text.current_idx = 0

			if reset_button.is_pressed(mouse_pos, mouse_pressed):
				self.avg_battle_timer = 0.29
				self.reset_level()
				self.save_settings()
				notif_text = 'Reset to default!'
				notif_start_time = pygame.time.get_ticks()

			# Variable texts
			avg_cps_text = pygame.font.Font(FONT, 28).render(f'Average CPS (characters per second): {avg_cps}', True, WHITE)
			avg_cps_text_rect = avg_cps_text.get_rect(center=(SCREEN_WIDTH/2, SCREEN_HEIGHT/4 + 60))

			notif = pygame.font.Font(FONT, 24).render(notif_text, True, WHITE)
			notif_rect = notif.get_rect(center=(SCREEN_WIDTH/2, SCREEN_HEIGHT/2 + 50))

			# Draw everything to the screen
			self.screen.fill(BLACK)
			test_text.draw_text()
			self.screen.blit(warning, warning_rect)
			self.screen.blit(subtitle, subtitle_rect)
			self.screen.blit(avg_cps_text, avg_cps_text_rect)
			self.screen.blit(back_button.image, back_button.rect)
			self.screen.blit(restart_button.image, restart_button.rect)
			self.screen.blit(save_button.image, save_button.rect)
			self.screen.blit(reset_button.image, reset_button.rect)

			# Show notification for 5 seconds
			duration = pygame.time.get_ticks() - notif_start_time
			if duration < 5000:
				self.screen.blit(notif, notif_rect)

			self.clock.tick(FPS)
			pygame.display.update()	

	def check_completion(self, player):
		# Check if all enemies are dead
		if not self.enemies:
			if not self.door_sound_played:  # Ensure sound plays only once
				door_channel.play(door_sound)
				self.door_sound_played = True

			# Check if players rect collides with door rect	
			hits = pygame.sprite.spritecollide(player, self.door, False)
			if hits:
				# Increase mapsize, number of enemies, number of patches
				mapsize_increase = random.randint(0, 4)
				self.mapsize = min(self.mapsize + mapsize_increase, 30)

				# Increase number of enemies based on probability
				enemy_multiplier = [0, 1, 2, 3]
				enemy_probability = [0.15, 0.5, 0.3, 0.05]
				self.num_enemies = min(self.num_enemies + random.choices(enemy_multiplier, enemy_probability)[0], 50) # Maximum 50 enemies
				self.num_patches = min(self.num_patches + random.randint(1,4), 30) # Maximum 30 patches

				# Increase timer speed for each enemy
				for enemy in enemy_type_list:
					if (self.avg_battle_timer + enemy[3]) > 0.1:
						enemy[3] = enemy[3] ** 1.8
					elif (self.avg_battle_timer + enemy[3]) > 0.06: # 0.05 is the limit
						enemy[3] -= 0.01

				# Increase probability for more difficult enemies and decrease for easier enemies
				base_Bunny_probability = base_enemy_type_probabilities[0]
				base_RedPanda_probability = base_enemy_type_probabilities[1]
				base_Ghost_probability = base_enemy_type_probabilities[2]

				if self.level < 2: # Smaller change than further levels
					Ghost_probability = min(base_Ghost_probability + 0.03, 1)
					Bunny_probability = max(base_Bunny_probability - 0.02, 0)
					RedPanda_probability = max(base_RedPanda_probability - 0.01, 0)
				else:
					Ghost_probability = min(base_Ghost_probability + 0.06, 1)
					Bunny_probability = max(base_Bunny_probability - 0.04, 0)
					RedPanda_probability = max(base_RedPanda_probability - 0.02, 0)
				self.enemy_type_probabilities = [Bunny_probability, RedPanda_probability, Ghost_probability]

				# Increase level and mark as complete
				self.level += 1
				self.level_complete = True
				self.save_settings()
				self.new()

	def reset_level(self):
		# If there are sprites, kill them
		if hasattr(self, 'all_sprites'):
			for sprite in self.all_sprites:
				sprite.kill()

		pygame.time.set_timer(28, 0) # End battle timer

		# Reset all variables to default
		self.in_battle = False
		self.current_enemy = None
		self.battle_text = None
		self.hp = 100
		self.mapsize = 15
		self.num_enemies = 1
		self.num_patches = 4

		self.level = 1
		self.highest_cps = 0

		self.enemy_type_probabilities = [0,0,0]
		self.enemy_type_probabilities[0] = base_enemy_type_probabilities[0]
		self.enemy_type_probabilities[1] = base_enemy_type_probabilities[1]
		self.enemy_type_probabilities[2] = base_enemy_type_probabilities[2]

		enemy_type_list[0][3] = base_enemy_typing_timer[0]
		enemy_type_list[1][3] = base_enemy_typing_timer[1]
		enemy_type_list[2][3] = base_enemy_typing_timer[2]

		# Delete tilemap if it exists
		if hasattr(self, 'tilemap'):
			delattr(self, 'tilemap')

		self.save_settings()

	def save_settings(self):
		if self.font == ALT_FONT:
		# A for accessible, D for default
			font = "A"
		else:
			font = "D"

		# Join settings into a string
		with open("settings.txt", "w") as settings:
			settings_text = (str(self.name) + "\n"
			+ str(self.avg_battle_timer) + "\n"
			+ str(self.flash_allowed) + "\n"
			+ str(font) + "\n"
			+ str(self.highest_cps) + "\n"
			+ str(self.level) + "\n"
			+ str(self.mapsize) + "\n"
			+ str(self.num_enemies) + "\n"
			+ str(self.num_patches) + "\n"
			+ str(self.enemy_type_probabilities) + "\n"
			+ str(enemy_type_list[0][3]) + "\n"
			+ str(enemy_type_list[1][3]) + "\n"
			+ str(enemy_type_list[2][3]))

			if hasattr(self, 'tilemap'):
				settings_text += "\n" + str(self.tilemap)
			settings.write(settings_text) # Save settings to file

	def start_battle(self, enemy):
		# Play battle music
		pygame.mixer.music.load("img/battle.mp3")
		pygame.mixer.music.play(loops=-1, start= 1, fade_ms=2000)

		# Initalise variables
		self.hp = 100
		self.in_battle = True
		self.current_enemy = enemy

		if self.level == 1: # Specific sentences for the first level
			chosen_text = random.choice(battle_text_list[0])
		else: # Can be modified to have more complex sentences in further levels
			chosen_text = random.choice(battle_text_list[1])
		
		# Battle text and timer speed
		self.battle_text = Text(self, chosen_text, 30, BLACK, GLOWBLUE, WHITE)
		timer_per_char = enemy.battle_timer_speed
		self.timer_speed = int(max(timer_per_char * len(self.battle_text.content), 1)) # Multiply timer per character by number of characters
		
		# Set start times
		self.battle_start_time = pygame.time.get_ticks()
		self.typing_start_time = 0

	def battle_timer(self):
		# Take 0.1% of damage to HP
		self.hp = max(self.hp - 0.1, 0)

		# If HP drops to 0 or below, game over
		if self.hp <= 0:
			self.game_over()

	def end_battle(self):
		# Play game music
		pygame.mixer.music.load("img/dungeon.mp3")
		pygame.mixer.music.play(loops=-1,fade_ms=4000)

		# End battle and delete enemy
		self.in_battle = False
		self.map.remove_enemy(self.current_enemy.init_map_x, self.current_enemy.init_map_y)
		self.current_enemy.kill()
		self.current_enemy = None
		self.battle_text = None
		pygame.time.set_timer(28, 0) # End battle timer
		self.save_settings()

		# Store the time the battle ended
		self.battle_end_time = pygame.time.get_ticks()

	def fade_out(self, start_time, duration=10, colour=WHITE):
		# Fade out for a duration from the start time

		overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
		fade_alpha = pygame.time.get_ticks() - start_time

		# Calculate overlay intensity
		alpha = min(255, fade_alpha * (1/duration))  # Goes from 0 to 255

		# Create overlay
		overlay.set_alpha(alpha)
		overlay.fill(colour)
		self.screen.blit(overlay, (0, 0))

		# Return true when fade is done
		if alpha == 255:
			return True
	
	def fade_in(self, start_time, duration, colour=WHITE):
		# Fade in for a duration from the start time

		overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)

		fade_alpha = pygame.time.get_ticks() - start_time

		# Calculate overlay intensity
		alpha = max(0, 255 - (fade_alpha * (1/duration)))  # Goes from 255 to 0

		# Create overlay
		overlay.set_alpha(alpha)
		overlay.fill(colour)
		self.screen.blit(overlay, (0, 0))

		# Return true when fade is done
		if alpha == 0:
			return True

g = Game()
g.intro_scene()
g.menu_screen()
g.new()

while g.running:
	g.main()
	g.game_over()
	g.save_settings()

pygame.quit()
sys.exit()