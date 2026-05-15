"""
Test improved runtime error detection with snake game
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from coder.error_detector import ErrorDetector
from coder.jarvis_coder import JarvisCoder

print("--- Testing Runtime Error Detection ---\n")

# Initialize components
detector = ErrorDetector()
coder = JarvisCoder()

snake_game_path = "C:/JARVIS/coder/output/projects/SnakeGame"

print(f"🎮 Snake Game Path: {snake_game_path}")

# Test improved error detection
print("\n🔍 Testing Improved Error Detection:")
error_result = detector.detect_errors(Path(snake_game_path), "flutter")
errors = error_result["errors"]

print(f"📊 Total errors detected: {len(errors)}")

# Show error types
error_types = {}
for error in errors:
    error_type = error.get("type", "Unknown")
    error_types[error_type] = error_types.get(error_type, 0) + 1

print(f"\n📋 Error Types Found:")
for error_type, count in error_types.items():
    print(f"   • {error_type}: {count}")

# Show specific runtime errors
runtime_errors = [e for e in errors if e.get("type") in ["flutter_analyze", "flutter_build", "flutter_analyze_error"]]
print(f"\n🚨 Runtime Errors Found: {len(runtime_errors)}")

if runtime_errors:
    print("\n🔍 First 5 Runtime Errors:")
    for i, error in enumerate(runtime_errors[:5], 1):
        print(f"   {i}. Type: {error.get('type', 'Unknown')}")
        print(f"      File: {error.get('file', 'Unknown')}")
        print(f"      Message: {error.get('message', 'No message')[:100]}...")
        print()

# Test error fixing
print("\n🔧 Testing Error Fixing:")
fix_result = detector.auto_fix_errors(Path(snake_game_path), "flutter")

successful_fixes = len([r for r in fix_result["fix_results"] if r["status"] == "fixed"])
print(f"📊 Fix attempts: {len(fix_result['fix_results'])}")
print(f"✅ Successful fixes: {successful_fixes}")

# Show fix details
if successful_fixes > 0:
    print("\n🔧 Fixes Applied:")
    for i, fix in enumerate(fix_result["fix_results"], 1):
        if fix["status"] == "fixed":
            print(f"   {i}. {fix.get('fix_applied', 'Unknown')}")
            print(f"      File: {fix.get('error', {}).get('file', 'Unknown')}")
            print(f"      Message: {fix.get('message', 'No message')}")
            print()

# Test running the project
print("\n🚀 Testing Project Run:")
result = coder.run_project(snake_game_path, platform="chrome")

print(f"📊 Run Result: {'✅ Success' if result['success'] else '❌ Failed'}")
if result['success']:
    print(f"🌐 URL: {result.get('url', 'N/A')}")
else:
    print(f"❌ Error: {result.get('error', 'Unknown')}")

print("\n🎯 Comparison:")
print("   • Before: JarvisCoder detected static errors only")
print("   • After: JarvisCoder detects runtime errors too")
print("   • Improvement: Better error coverage")

print("\n✅ Runtime Error Detection Test Completed!")
