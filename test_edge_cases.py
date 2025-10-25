#!/usr/bin/env python3
"""
Test script to verify edge cases for JSON parsing in the client.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from client import GameClient
from unittest.mock import Mock
import json

def test_edge_cases():
    """Test the _safe_json_or_text_response method with various edge cases."""
    print("Testing edge cases for _safe_json_or_text_response...")
    
    client = GameClient("TestPlayer", server_url="http://127.0.0.1:5000")
    
    # Test 1: Empty response
    print("\n1. Testing empty response...")
    mock_response = Mock()
    mock_response.text = ""
    mock_response.headers = {'content-type': 'application/json'}
    
    result = client._safe_json_or_text_response(mock_response)
    print(f"   Empty response result: {result}")
    assert result is None, "Empty response should return None"
    print("   ✓ Empty response handled correctly")
    
    # Test 2: HTML error page
    print("\n2. Testing HTML error page...")
    mock_response = Mock()
    mock_response.text = "<html><body><h1>404 Not Found</h1></body></html>"
    mock_response.headers = {'content-type': 'text/html'}
    
    result = client._safe_json_or_text_response(mock_response)
    print(f"   HTML response result: {result}")
    assert result == "<html><body><h1>404 Not Found</h1></body></html>", "HTML response should return as text"
    print("   ✓ HTML response handled correctly")
    
    # Test 3: Valid JSON
    print("\n3. Testing valid JSON response...")
    mock_response = Mock()
    mock_response.text = '{"id": "123", "game": "456"}'
    mock_response.headers = {'content-type': 'application/json'}
    mock_response.json.return_value = {"id": "123", "game": "456"}
    
    result = client._safe_json_or_text_response(mock_response)
    print(f"   Valid JSON result: {result}")
    assert result == {"id": "123", "game": "456"}, "Valid JSON should be parsed correctly"
    print("   ✓ Valid JSON handled correctly")
    
    # Test 4: Plain text error (like from server)
    print("\n4. Testing plain text error response...")
    mock_response = Mock()
    mock_response.text = "error: nonexistent game"
    mock_response.headers = {'content-type': 'text/plain'}
    
    result = client._safe_json_or_text_response(mock_response)
    print(f"   Plain text error result: {result}")
    assert result == "error: nonexistent game", "Plain text error should return as text"
    print("   ✓ Plain text error handled correctly")
    
    # Test 5: Invalid JSON with proper content-type
    print("\n5. Testing invalid JSON with JSON content-type...")
    mock_response = Mock()
    mock_response.text = "invalid json content"
    mock_response.headers = {'content-type': 'application/json'}
    # This will cause json.loads to fail, so it should return the text
    mock_response.json.side_effect = json.JSONDecodeError("Invalid JSON", "invalid json content", 0)
    
    result = client._safe_json_or_text_response(mock_response)
    print(f"   Invalid JSON result: {result}")
    assert result == "invalid json content", "Invalid JSON should return as text"
    print("   ✓ Invalid JSON handled correctly")
    
    print("\n✓ All edge case tests passed!")
    return True

def main():
    print("Testing edge cases for JSON parsing error fix")
    print("=" * 50)
    
    success = test_edge_cases()
    
    print("\n" + "=" * 50)
    if success:
        print("✓ All edge case tests passed!")
        print("The client now properly handles all edge cases for response parsing.")
    else:
        print("✗ Some tests failed.")
    
    return success

if __name__ == "__main__":
    main()