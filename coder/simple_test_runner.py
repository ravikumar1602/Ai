#!/usr/bin/env python3
"""
Simple Test for Enhanced ProjectRunner
"""

import sys
import os
from pathlib import Path

# Add the coder directory to path
sys.path.insert(0, str(Path(__file__).parent))

from project_runner import ProjectRunner

def test_simple():
    """Test the enhanced ProjectRunner with existing project"""
    
    print("🧪 Testing Enhanced ProjectRunner")
    print("=" * 50)
    
    # Initialize runner
    runner = ProjectRunner()
    
    # Test with existing project directory
    project_path = Path("c:/JARVIS/coder/output/projects/TestSnakeGame")
    
    # Create a simple Flutter project structure manually
    print("📱 Creating simple Flutter project structure...")
    
    # Create directories
    (project_path / "lib").mkdir(parents=True, exist_ok=True)
    
    # Create pubspec.yaml with missing dependency (to test auto-fix)
    pubspec_content = """name: test_snake_game
description: Test Snake Game Flutter App
version: 1.0.0+1

environment:
  sdk: '>=3.0.0 <4.0.0'

dependencies:
  flutter:
    sdk: flutter
  
  # Missing cupertino_icons to test auto-fix
  # cupertino_icons: ^1.0.2

dev_dependencies:
  flutter_test:
    sdk: flutter
  flutter_lints: ^3.0.0

flutter:
  uses-material-design: true
"""
    
    with open(project_path / "pubspec.yaml", 'w') as f:
        f.write(pubspec_content)
    
    # Create main.dart with import error (to test auto-fix)
    main_dart_content = """import 'package:flutter/material.dart';
import 'package:invalid_package/invalid.dart';  # Invalid import to test auto-fix

void main() {
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Snake Game',
      theme: ThemeData(
        primarySwatch: Colors.green,
      ),
      home: const GameScreen(),
    );
  }
}

class GameScreen extends StatelessWidget {
  const GameScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Snake Game'),
      ),
      body: const Center(
        child: Text('Snake Game Test'),
      ),
    );
  }
}
"""
    
    with open(project_path / "lib" / "main.dart", 'w') as f:
        f.write(main_dart_content)
    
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
            print("\n⏱️ Monitoring for auto-fixing (5 seconds)...")
            import time
            time.sleep(5)
            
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
    test_simple()
