#!/usr/bin/env python3
"""
Create Flutter Snake Game using JarvisCoder
"""

import sys
from pathlib import Path

# Add the coder directory to path
sys.path.insert(0, str(Path(__file__).parent))

from jarvis_coder import JarvisCoder

def create_snake_game():
    """Create Flutter Snake Game using JarvisCoder"""
    
    print("🐍 JarvisCoder - Creating Flutter Snake Game")
    print("=" * 50)
    
    # Initialize JarvisCoder
    coder = JarvisCoder()
    
    # Request for Snake Game
    request = """Create a complete Flutter Snake Game with the following features:
    - Classic snake game mechanics
    - Score tracking
    - Game over detection
    - Touch controls for mobile
    - Keyboard controls for web/desktop
    - Modern UI with animations
    - Pause/resume functionality
    - High score storage
    - Sound effects (optional)
    - Responsive design"""
    
    print(f"📝 Request: {request}")
    print("\n🚀 Generating Snake Game...")
    
    try:
        # Generate project
        result = coder.create_project(request)
        
        if result["success"]:
            print("\n✅ Snake Game created successfully!")
            print(f"📁 Project Path: {result['project_path']}")
            print(f"🔧 Technology: {result['technology']}")
            print(f"📱 Platform: {result['platform']}")
            
            # Run the project with enhanced error detection
            print("\n🚀 Running Snake Game with enhanced error detection...")
            run_result = coder.run_project(
                result['project_path'],
                result['technology'],
                result['platform']
            )
            
            if run_result["success"]:
                print("\n🎮 Snake Game is running!")
                print(f"🌐 URL: {run_result.get('url', 'N/A')}")
                print(f"📱 Platform: {run_result.get('platform')}")
            else:
                print(f"\n❌ Failed to run: {run_result.get('error', 'Unknown error')}")
        else:
            print(f"\n❌ Failed to create: {result.get('error', 'Unknown error')}")
    
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    create_snake_game()
