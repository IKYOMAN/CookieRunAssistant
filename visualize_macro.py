import json
import matplotlib.pyplot as plt

def plot_macro_timeline(json_file="gold.json"):
    print(f"📊 Loading macro data from {json_file}...")
    
    try:
        with open(json_file, 'r') as f:
            sequence = json.load(f)
    except FileNotFoundError:
        print(f"❌ Error: Could not find {json_file}")
        return

    current_time = 0.0
    jumps = []
    slides = []

    # Parse the JSON and calculate absolute start times
    for step in sequence:
        delay = step.get("delay", 0.0)
        current_time += delay
        
        action = step.get("action")
        # Jumps default to a tiny visual sliver if no hold_time exists
        hold_time = step.get("hold_time", 0.05) 
        
        if action == "tap":
            jumps.append((current_time, hold_time))
        elif action == "hold":
            slides.append((current_time, hold_time))
            
        # Add the physical action time to the running clock
        current_time += hold_time 

    # Create the graph
    fig, ax = plt.subplots(figsize=(12, 4))
    
    # Plot Jumps (Y-axis level 10, height 5)
    if jumps:
        ax.broken_barh(jumps, (10, 5), facecolors='tab:blue', label='Jump (Tap)')
    
    # Plot Slides (Y-axis level 20, height 5)
    if slides:
        ax.broken_barh(slides, (20, 5), facecolors='tab:orange', label='Slide (Hold)')

    # Formatting the visualizer
    ax.set_ylim(5, 30)
    ax.set_xlim(0, current_time + 1)
    ax.set_xlabel('Time (Seconds)')
    ax.set_yticks([12.5, 22.5])
    ax.set_yticklabels(['Jumps', 'Slides'])
    ax.grid(True, axis='x', linestyle='--', alpha=0.7)
    ax.set_title(f"Macro Execution Timeline: {json_file}")
    ax.legend(loc='upper right')

    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    plot_macro_timeline("gold.json")