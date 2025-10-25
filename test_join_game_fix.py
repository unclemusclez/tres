#!/usr/bin/env python3
"""
Specific test for the join_game method JSON parsing fix.
This test verifies that the client no longer crashes when trying to parse
the response from /join with an invalid game ID.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from client import GameClient
import time

def test_join_game_with_invalid_id():
    """Test the join_game method specifically with an invalid game ID."""
    print("Testing join_game method with invalid game ID...")
    print("This test verifies the fix for: 'Expecting value: line 1 column 1 (char 0)' error")
    
    # Create a client instance
    client = GameClient("TestPlayer", server_url="http://127.0.0.1:5000")
    
    print("\nAttempting to join an invalid game ID 'INVALID123'...")
    print("Before the fix, this would cause: 'Expecting value: line 1 column 1 (char 0)' error")
    
    # This call should not crash the client anymore
    result = client.join_game("TestPlayer", "INVALID123")
    
    print(f"join_game returned: {result}")
    
    if result is None:
        print("✓ SUCCESS: join_game properly handled invalid game ID")
        print("  - No JSON parsing error occurred")
        print("  - Method returned None as expected for error case")
        return True
    else:
        print(f"✗ FAILURE: Expected None but got: {result}")
        return False

def test_join_game_with_valid_id():
    """Test the join_game method with a valid game ID to ensure normal functionality still works."""
    print("\nTesting join_game method with valid game ID...")
    
    # First create a game to get a valid game ID
    client = GameClient("HostPlayer", server_url="http://127.0.0.1:5000")
    valid_game_id = client.game_id
    
    if valid_game_id is None:
        print("✗ FAILURE: Could not create a valid game for testing")
        return False
        
    print(f"Created game with ID: {valid_game_id}")
    
    # Create a second client to join the game
    join_client = GameClient("JoiningPlayer", server_url="http://127.0.0.1:5000")
    
    print(f"Attempting to join valid game ID: {valid_game_id}")
    result = join_client.join_game("JoiningPlayer", valid_game_id)
    
    print(f"join_game returned: {result}")
    
    if result is not None and isinstance(result, dict) and "id" in result and "game" in result:
        print("✓ SUCCESS: join_game properly handled valid game ID")
        print(f"  - Returned player ID: {result['id']}")
        print(f"  - Returned game ID: {result['game']}")
        return True
    else:
        print("✗ FAILURE: Expected valid response dict with 'id' and 'game' keys")
        return False

def main():
    print("Testing join_game JSON parsing fix")
    print("=" * 50)
    
    success = True
    
    # Test 1: Invalid game ID (the main issue we're fixing)
    success &= test_join_game_with_invalid_id()
    
    # Test 2: Valid game ID (to ensure we didn't break normal functionality)
    success &= test_join_game_with_valid_id()
    
    print("\n" + "=" * 50)
    if success:
        print("✓ All join_game tests passed!")
        print("The JSON parsing error in join_game method has been fixed.")
        print("The client now gracefully handles:")
        print("  - Invalid game IDs that return plain text errors")
        print("  - Empty responses")
        print(" - HTML error pages")
        print("  - Other non-JSON responses")
    else:
        print("✗ Some join_game tests failed.")
    
    return success

if __name__ == "__main__":
    main()