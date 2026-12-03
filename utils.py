import streamlit as st


def get_custom_css():
    return """
    <style>

    .stApp {
        background-color: #0f172a;
        color: white;
    }

    .neon-title {
        text-align:center;
        font-size:3rem;
        font-weight:bold;
        color:#00f2fe;
        margin-bottom:10px;
    }

    .neon-subtitle {
        text-align:center;
        color:#cbd5e1;
        margin-bottom:20px;
    }

    .dashboard-card {
        background:#1e293b;
        padding:20px;
        border-radius:15px;
        margin-bottom:20px;
    }

    .glow {
        box-shadow:0 0 15px rgba(0,242,254,0.4);
    }

    .stats-container {
        display:flex;
        justify-content:space-between;
        gap:10px;
    }

    .stat-box {
        flex:1;
        background:#334155;
        padding:15px;
        border-radius:10px;
        text-align:center;
    }

    .stat-label {
        font-size:14px;
        color:#cbd5e1;
    }

    .stat-value {
        font-size:24px;
        font-weight:bold;
        color:#00f2fe;
    }

    .leaderboard-table {
        width:100%;
        border-collapse:collapse;
    }

    .leaderboard-table th,
    .leaderboard-table td {
        border:1px solid #475569;
        padding:8px;
        text-align:center;
    }

    .badge-card {
        background:#334155;
        padding:10px;
        border-radius:10px;
        margin:5px 0;
    }

    </style>
    """


def play_sound(sound_type):
    """
    Placeholder function.
    Add pygame or playsound later if needed.
    """
    pass


def generate_badges(grid_size,
                     moves,
                     elapsed_time,
                     score,
                     used_hints):

    badges = []

    if elapsed_time < 60:
        badges.append({
            "emoji": "⚡",
            "name": "Speed Runner",
            "desc": "Solved under 60 seconds",
            "rarity": "Rare"
        })

    if moves < 20:
        badges.append({
            "emoji": "🎯",
            "name": "Precision Master",
            "desc": "Solved with very few moves",
            "rarity": "Epic"
        })

    if not used_hints:
        badges.append({
            "emoji": "🧠",
            "name": "Puzzle Genius",
            "desc": "Completed without hints",
            "rarity": "Legendary"
        })

    if grid_size == 5:
        badges.append({
            "emoji": "🔥",
            "name": "Hardcore Challenger",
            "desc": "Attempted Hard Mode",
            "rarity": "Epic"
        })

    if score > 800:
        badges.append({
            "emoji": "🏆",
            "name": "Champion",
            "desc": "High Score Achieved",
            "rarity": "Legendary"
        })

    return badges