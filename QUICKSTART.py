#!/usr/bin/env python3
"""
Quick Start Guide for AI-Powered Virtual Drawing System

This file demonstrates basic usage of the virtual drawing system
and can be used as a reference for getting started quickly.
"""

import os
import sys

def print_banner():
    """Print welcome banner"""
    print("\n" + "="*80)
    print(" "*20 + "AI-POWERED VIRTUAL DRAWING SYSTEM")
    print(" "*25 + "Quick Start Guide")
    print("="*80 + "\n")

def check_requirements():
    """Check if all required packages are installed"""
    print("[1] Checking dependencies...")
    
    required_packages = {
        'cv2': 'opencv-python',
        'mediapipe': 'mediapipe',
        'numpy': 'numpy',
    }
    
    missing_packages = []
    
    for module, package in required_packages.items():
        try:
            __import__(module)
            print(f"    ✓ {package} - OK")
        except ImportError:
            print(f"    ✗ {package} - MISSING")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n⚠️  Missing packages detected!")
        print(f"Install with: pip install {' '.join(missing_packages)}")
        return False
    
    print("\n✓ All dependencies installed!\n")
    return True

def print_quick_tips():
    """Print quick tips for using the system"""
    print("[2] Quick Tips for Best Results:\n")
    
    tips = [
        ("Lighting", "Use a well-lit environment for best hand detection"),
        ("Distance", "Keep hand 20-60cm away from camera"),
        ("Stability", "Try to keep hand steady while drawing"),
        ("Gestures", "Make clear, deliberate hand movements"),
        ("Colors", "Press 'C' to change color, 'B' for brush size"),
        ("Saving", "Press 'D' to save your drawing with timestamp"),
    ]
    
    for tip_title, tip_text in tips:
        print(f"  • {tip_title:12} → {tip_text}")
    
    print()

def print_gesture_guide():
    """Print gesture control guide"""
    print("[3] Gesture Controls:\n")
    
    gestures = [
        ("INDEX EXTENDED", "Draw on canvas", "Keep index finger extended, other fingers down"),
        ("FIST CLOSED", "Erase all drawings", "Close all fingers tightly"),
        ("OPEN HAND", "Stop drawing", "Open all fingers without drawing"),
    ]
    
    for gesture, action, description in gestures:
        print(f"  {gesture:20} → {action:25}")
        print(f"     How: {description}\n")

def print_keyboard_controls():
    """Print keyboard control guide"""
    print("[4] Keyboard Controls:\n")
    
    controls = [
        ("C", "Cycle through colors (Red, Green, Blue, Yellow, Purple, Cyan, Black, Orange)"),
        ("B", "Cycle through brush sizes (3px, 5px, 8px, 12px, 16px)"),
        ("D", "Save drawing to PNG file with timestamp"),
        ("Q", "Quit the application"),
    ]
    
    for key, action in controls:
        print(f"  [{key}] {action}")
    
    print()

def print_setup_instructions():
    """Print setup instructions"""
    print("[5] Setup Instructions:\n")
    
    instructions = [
        "1. Install dependencies: pip install -r requirements.txt",
        "2. Ensure your webcam is connected",
        "3. Run: python virtual_drawing.py",
        "4. Allow camera access when prompted by OS",
        "5. Position your hand in front of the camera",
        "6. Extend your index finger to start drawing!",
    ]
    
    for instruction in instructions:
        print(f"  {instruction}")
    
    print()

def print_troubleshooting():
    """Print basic troubleshooting guide"""
    print("[6] Troubleshooting:\n")
    
    problems = [
        ("No hand detected", [
            "• Check camera lens is clean",
            "• Improve lighting in the room",
            "• Position hand clearly in frame",
            "• Ensure hand is not too small or large in view",
        ]),
        ("Shaky drawing", [
            "• Move hand more slowly",
            "• Improve lighting conditions",
            "• Keep hand more stable",
            "• Reduce brush size for more control",
        ]),
        ("Low FPS", [
            "• Close other applications",
            "• Check USB camera connection",
            "• Ensure adequate CPU resources",
            "• Reduce resolution if needed",
        ]),
    ]
    
    for problem, solutions in problems:
        print(f"  Problem: {problem}")
        for solution in solutions:
            print(f"    {solution}")
        print()

def print_system_info():
    """Print system information"""
    print("[7] System Information:\n")
    
    try:
        import cv2
        import mediapipe as mp
        import numpy as np
        
        print(f"  OpenCV Version: {cv2.__version__}")
        print(f"  MediaPipe Version: {mp.__version__}")
        print(f"  NumPy Version: {np.__version__}")
        print(f"  Python Version: {sys.version.split()[0]}")
        print()
    except Exception as e:
        print(f"  Error reading versions: {e}\n")

def print_next_steps():
    """Print next steps"""
    print("[8] Next Steps:\n")
    
    steps = [
        "✓ Read DRAWING_SYSTEM_README.md for detailed documentation",
        "✓ Explore color and brush size options",
        "✓ Practice drawing different shapes and letters",
        "✓ Save your artwork using the 'D' key",
        "✓ Check out performance metrics on screen",
    ]
    
    for step in steps:
        print(f"  {step}")
    
    print()

def main():
    """Main quick start guide"""
    print_banner()
    
    if not check_requirements():
        print("\n⚠️  Please install missing dependencies before running the system.")
        return
    
    print_quick_tips()
    print_gesture_guide()
    print_keyboard_controls()
    print_setup_instructions()
    print_troubleshooting()
    print_system_info()
    print_next_steps()
    
    print("="*80)
    print("Ready to start? Run: python virtual_drawing.py")
    print("="*80 + "\n")

if __name__ == "__main__":
    main()
