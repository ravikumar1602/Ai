#!/usr/bin/env python3
"""
Test Enhanced ProjectRunner with Real-time Error Detection and Auto-fixing
"""

import sys
import os
from pathlib import Path

# Add the coder directory to path
sys.path.insert(0, str(Path(__file__).parent))

from project_runner import ProjectRunner
from project_generator import ProjectStructureGenerator

def test_enhanced_runner():
    """Test the enhanced ProjectRunner with a Flutter project"""
    
    print("🧪 Testing Enhanced ProjectRunner")
    print("=" * 50)
    
    # Initialize components
    runner = ProjectRunner()
    generator = ProjectStructureGenerator()
    
    # Create a test Flutter project with intentional errors
    print("📱 Creating test Flutter project with intentional errors...")
    
    project_path = Path("c:/JARVIS/coder/output/projects/TestSnakeGame")
    
    # Generate Flutter project structure
    project_config = {
        "name": "TestSnakeGame",
        "description": "Test Snake Game Flutter App",
        "language": "flutter",
        "features": ["game", "animations", "sound"]
    }
    
    generator.generate_flutter_project(project_path, project_config)
    
    # Intentionally create some errors to test auto-fixing
    print("🐛 Introducing intentional errors for testing...")
    
    # 1. Remove a dependency from pubspec.yaml to trigger dependency error
    pubspec_path = project_path / "pubspec.yaml"
    if pubspec_path.exists():
        with open(pubspec_path, 'r') as f:
            content = f.read()
        
        # Remove cupertino_icons dependency
        content = content.replace("  cupertino_icons: ^1.0.2\n", "")
        
        with open(pubspec_path, 'w') as f:
            f.write(content)
    
    # 2. Create an import error in main.dart
    main_dart_path = project_path / "lib" / "main.dart"
    if main_dart_path.exists():
        with open(main_dart_path, 'r') as f:
            content = f.read()
        
        # Add an invalid import
        content = content.replace("import 'package:flutter/material.dart';", 
                                "import 'package:flutter/material.dart';\nimport 'package:invalid_package/invalid.dart';")
        
        with open(main_dart_path, 'w') as f:
            f.write(content)
    
    print("✅ Test project created with intentional errors")
    print(f"📁 Project path: {project_path}")
    
    # Test the enhanced runner
    print("\n🚀 Testing Enhanced ProjectRunner...")
    print("=" * 50)
    
    try:
        # Run the project with enhanced error detection
        result = runner.run_project(
            project_path=str(project_path),
            technology="flutter",
            platform="chrome"
        )
        
        print("\n📊 Test Results:")
        print(f"Success: {result.get('success', False)}")
        if result.get('success'):
            print(f"Platform: {result.get('platform')}")
            print(f"URL: {result.get('url', 'N/A')}")
            print(f"Monitoring Active: {result.get('monitoring_active', False)}")
        else:
            print(f"Error: {result.get('error', 'Unknown error')}")
        
        # Keep monitoring for a few seconds to see auto-fixing in action
        if result.get('monitoring_active'):
            print("\n⏱️ Monitoring for auto-fixing (10 seconds)...")
            import time
            time.sleep(10)
            
            # Stop monitoring
            runner.monitoring_active = False
            print("🛑 Monitoring stopped")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n🎯 Test completed!")
    print("The enhanced ProjectRunner should have:")
    print("1. ✅ Read terminal output in real-time")
    print("2. ✅ Detected dependency errors")
    print("3. ✅ Auto-fixed missing dependencies")
    print("4. ✅ Detected import errors")
    print("5. ✅ Attempted to fix import issues")

if __name__ == "__main__":
    test_enhanced_runner()
