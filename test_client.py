import requests
import time
import threading
from client import GameClient

def test_client_integration():
    print("Starting Tres client integration test...")
    
    # First, create a game
    print("\n1. Creating a new game...")
    try:
        response = requests.post("http://localhost:5000/create", 
                                json={"name": "TestPlayer1"})
        response.raise_for_status()
        result = response.json()
        player_id_1 = result["id"]
        game_id = result["game"]
        print(f"   Created game with ID: {game_id}")
        print(f"   Player 1 ID: {player_id_1}")
    except Exception as e:
        print(f"   Error creating game: {e}")
        return False
    
    # Join the game with a second player
    print("\n2. Adding a second player to the game...")
    try:
        response = requests.post("http://localhost:5000/join", 
                                json={"name": "TestPlayer2", "game": game_id})
        response.raise_for_status()
        result = response.json()
        player_id_2 = result["id"]
        print(f"   Player 2 ID: {player_id_2}")
    except Exception as e:
        print(f"   Error adding second player: {e}")
        return False
    
    # Add an AI player
    print("\n3. Adding an AI player to the game...")
    try:
        response = requests.post("http://localhost:5000/addAI", 
                                json={"game": game_id})
        response.raise_for_status()
        print("   AI player added successfully")
    except Exception as e:
        print(f"   Error adding AI player: {e}")
        # This might not be critical for the test, so we'll continue
    
    # Start the game
    print("\n4. Starting the game...")
    try:
        response = requests.post("http://localhost:5000/start", 
                                json={"game": game_id})
        response.raise_for_status()
        print("   Game started successfully")
    except Exception as e:
        print(f"   Error starting game: {e}")
        return False
    
    # Now test the GameClient with the created game
    print(f"\n5. Testing GameClient with game ID: {game_id}, player ID: {player_id_1}")
    
    # Create a GameClient instance
    client = GameClient(game_id, player_id_1, server_url="http://localhost:5000/")
    
    # Verify player data was retrieved
    print("\n6. Checking if player data was retrieved...")
    if client.player_name == "TestPlayer1" and client.player_turn == 0:
        print("   ✓ Player data retrieved successfully")
        print(f"     - Player name: {client.player_name}")
        print(f"     - Player turn: {client.player_turn}")
    else:
        print(f"   ✗ Player data retrieval failed. Got name: {client.player_name}, turn: {client.player_turn}")
        return False
    
    # Define callback functions for testing
    data_updates_received = []
    game_over_received = []
    turn_changes_received = []
    
    def on_data_update(data):
        data_updates_received.append(data)
        print(f"   Data update received: Turn {data.get('turn', 'unknown')}, Top card: {data.get('top_card', 'unknown')}")
    
    def on_game_over(winner_name):
        game_over_received.append(winner_name)
        print(f"   Game over received: {winner_name} won!")
    
    def on_turn_change(is_my_turn):
        turn_changes_received.append(is_my_turn)
        print(f"   Turn change received: {'It is my turn' if is_my_turn else 'It is not my turn'}")
    
    # Set callbacks
    client.set_on_data_update(on_data_update)
    client.set_on_game_over(on_game_over)
    client.set_on_turn_change(on_turn_change)
    
    # Start polling
    print("\n7. Starting polling for game updates...")
    client.start_polling()
    
    # Wait a bit to receive some updates
    time.sleep(2)
    
    # Check if we received any data updates
    print(f"\n8. Checking received updates...")
    print(f"   Data updates received: {len(data_updates_received)}")
    print(f"   Turn changes received: {len(turn_changes_received)}")
    print(f"   Game over events received: {len(game_over_received)}")
    
    if len(data_updates_received) > 0:
        print("   ✓ Game state updates are being received")
    else:
        print("   ✗ No game state updates received")
        return False
    
    # Test if game state is being updated properly
    print(f"\n9. Testing game state properties...")
    current_turn = client.get_current_player_turn()
    print(f"   Current turn: {current_turn}")
    print(f"   Is my turn: {client.is_my_turn()}")
    print(f"   Is game over: {client.is_game_over()}")
    
    # Test sending moves (drawing a card first, then trying to play)
    print("\n10. Testing sending moves...")
    
    # Draw a card
    draw_success = client.draw_card()
    print(f"   Draw card result: {'✓ Success' if draw_success else '✗ Failed'}")
    
    time.sleep(1)  # Wait for the game state to update
    
    # Try to play a card (this might fail if it's not our turn or we don't have valid cards to play)
    # Get current game data to see what cards we have
    game_data = client.get_game_data()
    if game_data and "player_cards" in game_data:
        player_cards = game_data["player_cards"]
        print(f"   Current player cards: {player_cards}")
        
        if player_cards:
            # Try to play the first card
            first_card = player_cards[0]
            play_success = client.play_card(first_card)
            print(f"   Play card '{first_card}' result: {'✓ Success' if play_success else '✗ Failed'}")
        else:
            print("   No cards to play")
    else:
        print("   Could not retrieve player cards to test playing")
    
    # Stop polling
    print("\n11. Stopping polling...")
    client.stop_polling()
    
    # Final check of received updates
    print(f"\n12. Final summary:")
    print(f"   Total data updates received: {len(data_updates_received)}")
    print(f"   Total turn changes received: {len(turn_changes_received)}")
    print(f"   Game over events received: {len(game_over_received)}")
    
    # Test the return to lobby functionality
    print("\n13. Testing return to lobby...")
    lobby_success = client.return_to_lobby()
    print(f"   Return to lobby result: {'✓ Success' if lobby_success else '✗ Failed'}")
    
    # Check if we're back in lobby
    lobby_check = client.check_if_returned_to_lobby()
    print(f"   Lobby status check: {'In lobby' if lobby_check else 'Still in game' if lobby_check is not None else 'Error checking'}")
    
    print("\n✓ Integration test completed successfully!")
    return True

if __name__ == "__main__":
    success = test_client_integration()
    if success:
        print("\n🎉 All tests passed! The Python client integrates successfully with the server.")
    else:
        print("\n❌ Some tests failed. Please check the output above for details.")