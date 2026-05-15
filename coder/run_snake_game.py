#!/usr/bin/env python3
"""
Run Flutter Snake Game with Enhanced ProjectRunner
"""

import sys
from pathlib import Path

# Add the coder directory to path
sys.path.insert(0, str(Path(__file__).parent))

from project_runner import ProjectRunner

def run_snake_game():
    """Run Snake Game with enhanced error detection and auto-fixing"""
    
    print("🐍 Running Flutter Snake Game with Enhanced Error Detection")
    print("=" * 60)
    
    # Initialize enhanced runner
    runner = ProjectRunner()
    
    # Snake Game project path
    project_path = "c:/JARVIS/coder/output/projects/SnakeGame"
    
    print(f"📁 Project Path: {project_path}")
    print(f"🔧 Technology: Flutter")
    print(f"📱 Platform: Chrome (Web)")
    
    print("\n🚀 Starting Snake Game with real-time monitoring...")
    print("=" * 60)
    
    try:
        # Run the project with enhanced error detection
        result = runner.run_project(
            project_path=project_path,
            technology="flutter",
            platform="chrome"
        )
        
        print("\n📊 Execution Results:")
        print(f"✅ Success: {result.get('success', False)}")
        
        if result.get('success'):
            print(f"🌐 Platform: {result.get('platform')}")
            print(f"🌐 URL: {result.get('url', 'N/A')}")
            print(f"🔍 Monitoring Active: {result.get('monitoring_active', False)}")
            
            if result.get('monitoring_active'):
                print("\n📱 Real-time monitoring is active!")
                print("🐛 Auto-fixing any errors that occur...")
                print("⏹️  Press Ctrl+C to stop monitoring")
                
                try:
                    # Keep monitoring alive
                    import time
                    while runner.monitoring_active:
                        time.sleep(1)
                except KeyboardInterrupt:
                    print("\n🛑 Stopping monitoring...")
                    runner.monitoring_active = False
                    print("✅ Monitoring stopped")
        else:
            print(f"❌ Error: {result.get('error', 'Unknown error')}")
            print(f"🔧 Platform: {result.get('platform', 'Unknown')}")
    
    except Exception as e:
        print(f"❌ Failed to run Snake Game: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n🎯 Snake Game execution completed!")

if __name__ == "__main__":
    run_snake_game()
