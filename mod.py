import re

with open('main.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Part 1: Replace states (alpha, bravo, charlie) with a loop
state_pattern = re.compile(
    r'alpha_sim_state = \{.*?"max_steps": 50\n\}\n',
    re.DOTALL
)

new_states = '''sim_states = {}
base_lat = 38.325323
base_lon = 38.436572

for _team_no in range(1, 31):
    type_of_movement = random.choice(["circle", "line"])
    
    if type_of_movement == "circle":
        radius_m = random.choice([150, 200, 250, 300, 350, 400, 500])
        sim_states[_team_no] = {
            "type": "circle",
            "center_lat": base_lat + random.uniform(-0.02, 0.02),
            "center_lon": base_lon + random.uniform(-0.02, 0.02),
            "radius_deg": radius_m / 111139.0,
            "phase": "moving_out",
            "current_radius": 0.0,
            "angle": random.uniform(0, 2 * math.pi),
            "tours": 0,
            "max_tours": random.randint(3, 10),
            "out_step": (radius_m / 111139.0) / 10.0,
            "angle_step": 20.0 / radius_m
        }
    else:
        dist_m = random.choice([500, 800, 1000, 1200, 1500])
        start_lat_t = base_lat + random.uniform(-0.02, 0.02)
        start_lon_t = base_lon + random.uniform(-0.02, 0.02)
        angle = random.uniform(0, 2 * math.pi)
        target_lat = start_lat_t + (dist_m / 111139.0) * math.cos(angle)
        target_lon = start_lon_t + (dist_m / 111139.0) * math.sin(angle)
        steps = random.randint(30, 80)
        sim_states[_team_no] = {
            "type": "line",
            "start_lat": start_lat_t,
            "start_lon": start_lon_t,
            "target_lat": target_lat,
            "target_lon": target_lon,
            "current_lat": start_lat_t,
            "current_lon": start_lon_t,
            "direction": 1,
            "tours": 0,
            "max_tours": random.randint(3, 10),
            "step_lat": (target_lat - start_lat_t) / steps,
            "step_lon": (target_lon - start_lon_t) / steps,
            "steps": 0,
            "max_steps": steps
        }
'''

content, num_subs = state_pattern.subn(new_states, content)
print(f"Replaced states: {num_subs}")

# Part 2: Replace generate_random_telemetry_for_team if/else block
telemetry_pattern = re.compile(
    r'    if team_no == 2: # ALPHA.*?    else:\n        enlem = round\(41\.50 \+ random\.uniform\(-0\.02, 0\.02\), 8\)\n        boylam = round\(36\.12 \+ random\.uniform\(-0\.02, 0\.02\), 8\)\n',
    re.DOTALL
)

new_telemetry = '''    if team_no in sim_states:
        state = sim_states[team_no]
        if state["type"] == "circle":
            if state["phase"] == "moving_out":
                state["current_radius"] += state["out_step"]
                if state["current_radius"] >= state["radius_deg"]:
                    state["current_radius"] = state["radius_deg"]
                    state["phase"] = "circling"
            elif state["phase"] == "circling":
                state["angle"] += state["angle_step"]
                if state["angle"] >= 2 * math.pi:
                    state["angle"] -= 2 * math.pi
                    state["tours"] += 1
                    if state["tours"] >= state["max_tours"]:
                        state["phase"] = "done"

            enlem = state["center_lat"] + state["current_radius"] * math.cos(state["angle"])
            lon_scale = math.cos(math.radians(state["center_lat"]))
            boylam = state["center_lon"] + (state["current_radius"] / lon_scale) * math.sin(state["angle"])

        elif state["type"] == "line":
            if state["tours"] < state["max_tours"]:
                state["steps"] += state["direction"]
                state["current_lat"] += state["direction"] * state["step_lat"]
                state["current_lon"] += state["direction"] * state["step_lon"]
                
                if state["direction"] == 1 and state["steps"] >= state["max_steps"]:
                    state["current_lat"] = state["target_lat"]
                    state["current_lon"] = state["target_lon"]
                    state["direction"] = -1
                elif state["direction"] == -1 and state["steps"] <= 0:
                    state["current_lat"] = state["start_lat"]
                    state["current_lon"] = state["start_lon"]
                    state["direction"] = 1
                    state["tours"] += 1

            enlem = state["current_lat"]
            boylam = state["current_lon"]
    else:
        enlem = round(41.50 + random.uniform(-0.02, 0.02), 8)
        boylam = round(36.12 + random.uniform(-0.02, 0.02), 8)
'''

content, num_subs = telemetry_pattern.subn(new_telemetry, content)
print(f"Replaced telemetry: {num_subs}")

# Part 3: Replace start_telemetry_simulation
sim_pattern = re.compile(
    r'            for team_no in \[2, 3, 4\]:',
    re.DOTALL
)

new_sim = '            for team_no in range(1, 31):'
content, num_subs = sim_pattern.subn(new_sim, content)
print(f"Replaced sim loop: {num_subs}")

with open('main.py', 'w', encoding='utf-8') as f:
    f.write(content)
print("done")
