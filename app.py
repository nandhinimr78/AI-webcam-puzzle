import streamlit as st
import cv2
import numpy as np
import time
from PIL import Image
import os
# Import custom modules
import database
import puzzle as pz
import camera as cam
import ai_helper as ai
import utils
# Try importing hand_tracking (which imports mediapipe)
try:
    import hand_tracking as ht
    MEDIAPIPE_AVAILABLE = True
except ImportError:
    MEDIAPIPE_AVAILABLE = False
# Set page config for a widescreen layout and custom dashboard title
st.set_page_config(
    page_title="AI Webcam Puzzle Challenge",
    page_icon="🧩",
    layout="wide",
    initial_sidebar_state="expanded"
)
# Initialize database
database.init_db()
# Initialize session state variables
if "player_name" not in st.session_state:
    st.session_state.player_name = "Player 1"
if "grid_size" not in st.session_state:
    st.session_state.grid_size = 3
if "game_mode" not in st.session_state:
    st.session_state.game_mode = "Click-to-Swap (Mouse)"
if "game_started" not in st.session_state:
    st.session_state.game_started = False
if "puzzle" not in st.session_state:
    st.session_state.puzzle = pz.WebcamPuzzle(st.session_state.grid_size)
if "captured_image" not in st.session_state:
    st.session_state.captured_image = None
if "selected_cell" not in st.session_state:
    st.session_state.selected_cell = None
if "used_hints" not in st.session_state:
    st.session_state.used_hints = False
if "show_hint" not in st.session_state:
    st.session_state.show_hint = False
if "hand_mode_active" not in st.session_state:
    st.session_state.hand_mode_active = False
# Lazy-loaded singletons in session state
if "camera_handler" not in st.session_state:
    st.session_state.camera_handler = cam.CameraHandler()
if "hand_tracker" not in st.session_state:
    try:
        st.session_state.hand_tracker = ht.HandTracker()
        st.success("Hand Tracker Loaded")
    except Exception as e:
        st.error(f"Hand Tracker Error: {e}")
        st.session_state.hand_tracker = None
# Inject Custom CSS for premium design
st.markdown(utils.get_custom_css(), unsafe_allow_html=True)
# ----------------- SIDEBAR: PLAYER PROFILE & LEADERBOARD -----------------
with st.sidebar:
    st.markdown('<div class="neon-title" style="font-size: 1.8rem;">PROFILE</div>', unsafe_allow_html=True)
    
    # Player Name
    player_name = st.text_input("Player Name", value=st.session_state.player_name, max_chars=15)
    if player_name != st.session_state.player_name:
        st.session_state.player_name = player_name
        
    st.markdown("---")
    st.markdown('<div class="neon-title" style="font-size: 1.8rem;">SETTINGS</div>', unsafe_allow_html=True)
    
    # Difficulty Selection
    grid_size_choice = st.selectbox(
        "Difficulty Grid Size",
        options=[3, 4, 5],
        format_func=lambda x: f"{x}x{x} ({'Easy' if x==3 else 'Medium' if x==4 else 'Hard'})",
        index=[3, 4, 5].index(st.session_state.grid_size)
    )
    if grid_size_choice != st.session_state.grid_size:
        st.session_state.grid_size = grid_size_choice
        st.session_state.puzzle = pz.WebcamPuzzle(grid_size_choice)
        st.session_state.selected_cell = None
        st.session_state.game_started = False
        st.session_state.show_hint = False
        
    # Game Mode Selection
    if MEDIAPIPE_AVAILABLE:
        mode_choice = st.radio(
            "Control Interface Mode",
            options=["Click-to-Swap (Mouse)", "Hand Gestures (AI Webcam)"],
            index=0 if st.session_state.game_mode == "Click-to-Swap (Mouse)" else 1
        )
    else:
        st.info("⚠️ Hand Gestures mode is disabled. Install `mediapipe` to enable webcam control.")
        mode_choice = "Click-to-Swap (Mouse)"
        st.session_state.game_mode = "Click-to-Swap (Mouse)"
    if mode_choice != st.session_state.game_mode:
        st.session_state.game_mode = mode_choice
        st.session_state.selected_cell = None
        st.session_state.show_hint = False
        if mode_choice == "Click-to-Swap (Mouse)":
            st.session_state.hand_mode_active = False
            st.session_state.camera_handler.stop()
            
    st.markdown("---")
    st.markdown('<div class="neon-title" style="font-size: 1.5rem;">LEADERBOARD</div>', unsafe_allow_html=True)
    
    # Leaderboard display
    leaderboard_data = database.get_leaderboard(st.session_state.grid_size)
    
    if leaderboard_data:
        # Custom HTML Table for Leaderboard
        table_html = """
        <table class="leaderboard-table">
            <thead>
                <tr>
                    <th>Rank</th>
                    <th>Player</th>
                    <th>Time</th>
                    <th>Moves</th>
                </tr>
            </thead>
            <tbody>
        """
        for rank, row in enumerate(leaderboard_data, 1):
            emoji = "🏆" if rank == 1 else "🥈" if rank == 2 else "🥉" if rank == 3 else f"#{rank}"
            table_html += f"""
                <tr>
                    <td>{emoji}</td>
                    <td>{row['player_name']}</td>
                    <td>{row['time_seconds']}s</td>
                    <td>{row['moves']}</td>
                </tr>
            """
        table_html += "</tbody></table>"
        st.markdown(table_html, unsafe_allow_html=True)
    else:
        st.info("No records yet for this grid size. Be the first to claim top rank!")
# ----------------- MAIN LAYOUT: PUZZLE DASHBOARD -----------------
st.markdown('<div class="neon-title">AI WEBCAM PUZZLE CHALLENGE</div>', unsafe_allow_html=True)
st.markdown('<div class="neon-subtitle">Solve puzzles using custom mouse drag-and-drop swaps or real-time AI hand gestures!</div>', unsafe_allow_html=True)
col1, col2 = st.columns([2, 3])
with col1:
    st.markdown('<div class="dashboard-card glow">', unsafe_allow_html=True)
    st.markdown("### 📸 Capture or Upload Image")
    
    tab_capture, tab_upload = st.tabs(["Webcam Capture", "Image Upload"])
    
    with tab_capture:
        # Camera logic
        st.write("Enable your webcam to capture your puzzle selfie.")
        
        # Open Camera preview button
        if not st.session_state.game_started:
            if st.button("🔌 Initialise Webcam Preview", use_container_width=True):
                if st.session_state.camera_handler.start():
                    st.success("Webcam connected successfully!")
                else:
                    st.error("Failed to connect to webcam. Please verify connection and permissions.")
                    
        # Webcam Snapshot container
        if st.session_state.camera_handler.cap is not None:
            # We show a static live shot or placeholder
            frame_img = st.session_state.camera_handler.capture_frame()
            if frame_img:
                st.image(frame_img, caption="Live Preview Feed", use_container_width=True)
                            
                # Webcam Snapshot container
                if st.session_state.camera_handler.cap is not None:
                    # We show a static live shot or placeholder
                    frame_img = st.session_state.camera_handler.capture_frame()
                    if frame_img:
                        st.image(frame_img, caption="Live Preview Feed", use_container_width=True)
                        
                # Capture button
        if st.button("📸 Capture Puzzle Photo", use_container_width=True):
            photo = st.session_state.camera_handler.capture_frame()

            if photo is not None:
                st.session_state.captured_image = photo
                st.session_state.puzzle.set_image(photo)
                st.success("Photo captured! Slicing completed.")
                st.session_state.camera_handler.stop()
                st.rerun()
            else:
                st.error("Failed to capture image. Ensure webcam is initialized.")

    with tab_upload:
        uploaded_file = st.file_uploader(
            "Upload custom image for your puzzle",
            type=["png", "jpg", "jpeg"]
        )

        if uploaded_file is not None:
            try:
                img = Image.open(uploaded_file)
                # Convert to RGB if needed
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                st.session_state.captured_image = img
                st.session_state.puzzle.set_image(img)
                st.success("Custom image loaded successfully!")
                st.image(img, caption="Uploaded Image", use_container_width=True)
            except Exception as e:
                st.error(f"Error loading image: {e}")
                
    st.markdown("</div>", unsafe_allow_html=True)
    
    # ----------------- GAME ACTIONS -----------------
    if st.session_state.captured_image is not None:
        st.markdown('<div class="dashboard-card">', unsafe_allow_html=True)
        st.markdown("### 🎮 Puzzle Controls")
        
        c_act1, c_act2 = st.columns(2)
        with c_act1:
            if st.button("🚀 Start Game & Shuffle", use_container_width=True, type="primary"):
                st.session_state.puzzle.shuffle()
                st.session_state.game_started = True
                st.session_state.used_hints = False
                st.session_state.show_hint = False
                st.session_state.selected_cell = None
                utils.play_sound("shuffle")
                
                # Activate Hand Mode if chosen
                if st.session_state.game_mode == "Hand Gestures (AI Webcam)":
                    st.session_state.hand_mode_active = True
                st.rerun()
                
        with c_act2:
            if st.button("🔄 Reset Puzzle", use_container_width=True):
                st.session_state.puzzle.reset()
                st.session_state.show_hint = False
                st.session_state.selected_cell = None
                st.rerun()
                
        if st.session_state.game_started:
            if st.button("💡 Ask AI for Hint", use_container_width=True):
                st.session_state.show_hint = True
                st.session_state.used_hints = True
                
        st.markdown("</div>", unsafe_allow_html=True)
with col2:
    # ----------------- STATS BOARD -----------------
    st.markdown('<div class="dashboard-card">', unsafe_allow_html=True)
    st.markdown("### 📊 Live Stats")
    
    elapsed = st.session_state.puzzle.get_elapsed_time() if st.session_state.game_started else st.session_state.puzzle.elapsed_time
    moves = st.session_state.puzzle.moves
    est_score = st.session_state.puzzle.calculate_score() if st.session_state.game_started else 0
    
    # Stats row
    st.markdown(f"""
    <div class="stats-container">
        <div class="stat-box">
            <div class="stat-label">⏱️ Timer</div>
            <div class="stat-value">{elapsed}s</div>
        </div>
        <div class="stat-box">
            <div class="stat-label">🔄 Moves</div>
            <div class="stat-value">{moves}</div>
        </div>
        <div class="stat-box">
            <div class="stat-label">⭐ Est. Score</div>
            <div class="stat-value">{est_score}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Show dynamic AI hints
    if st.session_state.game_started and st.session_state.show_hint:
        hint_info = ai.AIHelper.get_next_optimal_swap(st.session_state.puzzle.current_order)
        if hint_info:
            st.info(f"🤖 {hint_info[2]}")
        else:
            st.success("🤖 AI: The board is solved or you are one swap away!")
            
    st.markdown("</div>", unsafe_allow_html=True)
    # ----------------- PLAY ZONE -----------------
    st.markdown('<div class="dashboard-card glow">', unsafe_allow_html=True)
    st.markdown("### 🧩 Puzzle Board")
    
    if st.session_state.captured_image is None:
        st.warning("Please capture your photo or upload an image in the left panel to begin.")
    else:
        # GAME INTERFACE: CLICK-TO-SWAP (MOUSE)
        if st.session_state.game_mode == "Click-to-Swap (Mouse)":
            if not st.session_state.game_started:
                st.info("Click 'Start Game & Shuffle' above to begin.")
                # Show static solved preview
                grid_size = st.session_state.grid_size
                cols = st.columns(grid_size)
                for idx in range(grid_size * grid_size):
                    col_idx = idx % grid_size
                    cols[col_idx].image(st.session_state.puzzle.pieces[idx], use_container_width=True)
            else:
                # Active Gameplay: Render Interactive Grid
                grid_size = st.session_state.grid_size
                puzzle = st.session_state.puzzle
                
                # Check for win condition
                if puzzle.is_solved:
                    st.session_state.game_started = False
                    st.success(f"🎉 Solved in {puzzle.elapsed_time}s with {puzzle.moves} moves!")
                    
                    # Generate badges
                    badges = utils.generate_badges(grid_size, puzzle.moves, puzzle.elapsed_time, est_score, st.session_state.used_hints)
                    st.write("🏆 **Achievements Unlocked:**")
                    for b in badges:
                        st.markdown(f'<div class="badge-card">{b["emoji"]} <strong>{b["name"]}</strong> - {b["desc"]} ({b["rarity"]})</div>', unsafe_allow_html=True)
                        
                    # Save to db
                    database.save_score(st.session_state.player_name, grid_size, puzzle.moves, puzzle.elapsed_time, est_score)
                    utils.play_sound("win")
                    st.rerun()
                
                # Display current pieces
                for r in range(grid_size):
                    cols = st.columns(grid_size)
                    for c in range(grid_size):
                        idx = r * grid_size + c
                        piece_id = puzzle.current_order[idx]
                        
                        # Selection highlight styling
                        is_selected = (st.session_state.selected_cell == idx)
                        border_color = "#00f2fe" if is_selected else "transparent"
                        
                        # Render piece inside a styled container
                        cols[c].markdown(f"""
                        <div style="border: 3px solid {border_color}; border-radius: 8px; overflow: hidden; padding: 2px;">
                        </div>
                        """, unsafe_allow_html=True)
                        
                        cols[c].image(puzzle.pieces[piece_id], use_container_width=True)
                        
                        # Interaction Button
                        btn_label = f"🟢 Select Slot {idx+1}" if is_selected else f"Slot {idx+1}"
                        if cols[c].button(btn_label, key=f"cell_btn_{idx}"):
                            if st.session_state.selected_cell is None:
                                st.session_state.selected_cell = idx
                                st.rerun()
                            else:
                                # Swap!
                                src = st.session_state.selected_cell
                                dest = idx
                                st.session_state.selected_cell = None
                                
                                # Perform swap in logic
                                win_result = puzzle.swap_pieces(src, dest)
                                if win_result:
                                    utils.play_sound("win")
                                else:
                                    utils.play_sound("swap")
                                st.rerun()
                                
        # GAME INTERFACE: HAND GESTURE CONTROL (AR WEBCAM)
        elif st.session_state.game_mode == "Hand Gestures (AI Webcam)":
            if not st.session_state.game_started:
                st.info("Click 'Start Game & Shuffle' above to launch the interactive gesture webcam.")
            else:
                # Active Gameplay: Loop through frame capturing & MediaPipe Hand Tracking
                st.session_state.camera_handler.start()
                
                # Frame visual placeholder
                frame_placeholder = st.empty()
                
                # Keep loop run button
                stop_gesture_btn = st.button("🛑 Stop Hand Gestures (Snap Mouse mode)", use_container_width=True)
                if stop_gesture_btn:
                    st.session_state.hand_mode_active = False
                    st.session_state.game_mode = "Click-to-Swap (Mouse)"
                    st.session_state.camera_handler.stop()
                    st.rerun()
                
                # The video processing loop
                while st.session_state.hand_mode_active and st.session_state.game_started:
                    frame_img_cv = st.session_state.camera_handler.cap.read()[1]
                    if frame_img_cv is None:
                        st.warning("Webcam feed lost or disconnected. Snapping to Mouse Mode.")
                        st.session_state.hand_mode_active = False
                        st.session_state.game_mode = "Click-to-Swap (Mouse)"
                        st.session_state.camera_handler.stop()
                        st.rerun()
                        break
                        
                    # Mirror feed
                    frame_img_cv = cv2.flip(frame_img_cv, 1)
                    
                    # Track hands safely
                    if st.session_state.hand_tracker is not None:
                     if st.session_state.hand_tracker is not None:
                      hand_landmarks, frame_img_cv = st.session_state.hand_tracker.find_hands(
                       frame_img_cv,
                        draw=True
                    )
                    else:
                     hand_landmarks = None
                else:
                    hand_landmarks = None
                    
                    # Update board elements & check swaps
                    frame_img_cv, swap_performed = st.session_state.camera_handler.draw_puzzle_overlay(
                       frame_img_cv,
                        st.session_state.puzzle,
                        hand_landmarks,
                        st.session_state.hand_tracker
                    )
                    
                    if swap_performed:
                        utils.play_sound("swap")
                        # Rerun is tricky inside loop; we let the loop draw immediately, stats will update in the next loop pass
                        
                    # Display the active processed feed
                    frame_placeholder.image(frame_img_cv, channels="BGR", use_container_width=True)
                    
                    # Check win
                    if st.session_state.puzzle.is_solved:
                        st.session_state.game_started = False
                        st.session_state.hand_mode_active = False
                        st.session_state.camera_handler.stop()
                        utils.play_sound("win")
                        
                        # Save stats
                        database.save_score(
                            st.session_state.player_name,
                            st.session_state.grid_size,
                            st.session_state.puzzle.moves,
                            st.session_state.puzzle.elapsed_time,
                            st.session_state.puzzle.calculate_score()
                        )
                        st.success("🎉 Solved!")
                        st.rerun()
                        
                        
                    time.sleep(0.01) # Keep UI threads breathing
                    
    st.markdown("</div>", unsafe_allow_html=True)