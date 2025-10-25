import requests
import threading
import json
import time
from typing import Optional, Dict, Any, Callable, Union


class GameClient:
    """
    A Python client for the Tres (Uno clone) game that mirrors the functionality 
    of the JavaScript client in tres/docs/main.js
    """
    
    def __init__(self, player_name: str, game_id: Optional[str] = None, player_id: Optional[str] = None, server_url: str = "http://127.0.0.1:5000"):
        """
        Initialize the GameClient
        
        Args:
            player_name: The player's name
            game_id: The game identifier (optional, will create new game if not provided)
            player_id: The player identifier (optional, will be assigned by server if not provided)
            server_url: The server URL (default: "http://127.0.0.1:5000")
        """
        self.player_name = player_name
        self.server_url = server_url.rstrip('/') + '/'
        
        # Game state variables
        self.game_id = game_id
        self.player_id = player_id
        self.player_turn = None
        self.turn = 0
        self.game_over = False
        
        # Polling control
        self.polling_active = False
        self.polling_thread = None
        self.poll_interval = 0.5  # 500ms as in the JS client
        
        # Callbacks for game state updates
        self.on_data_update = None
        self.on_game_over = None
        self.on_turn_change = None
        
        # Initialize game - create new or join existing
        if game_id is None or player_id is None:
            # If game_id or player_id is not provided, create a new game
            print(f"Game ID or Player ID not provided, creating new game for player: {player_name}")
            result = self.create_game(player_name)
            if result:
                self.game_id = result.get("game")
                self.player_id = result.get("id")
                print(f"Created game with ID: {self.game_id}, Player ID: {self.player_id}")
            else:
                print("Failed to create game, please try again.")
                return
        else:
            # If game_id and player_id are provided, try to connect to existing game
            print(f"Initializing GameClient with game_id: {self.game_id}, player_id: {self.player_id}, server_url: {self.server_url}")
            # Retrieve player data on initialization
            self._get_player_data()
    
    def _get_player_data(self) -> Optional[Dict[str, Any]]:
        """
        Retrieve player data from the server

        Returns:
            Player data dictionary or None if request fails
        """
        try:
            url = f"{self.server_url}player_data"
            params = {"game": self.game_id, "id": self.player_id}
            print(f"Making request to {url} with params {params}")

            response = requests.get(url, params=params)
            print(f"Response status: {response.status_code}, Response text: {response.text}")
            response.raise_for_status()

            data = response.json()
            print(f"Received JSON data: {data}")

            if isinstance(data, dict) and "error" in data and data["error"] == "game not found":
                print("Error: Game not found in player data")
                return None
            
            self.player_name = data.get("name")
            self.player_turn = data.get("turn_number")
            
            return data
        except requests.exceptions.RequestException as e:
            print(f"Network error getting player data: {e}")
            return None
        except json.JSONDecodeError as e:
            print(f"JSON decode error getting player data: {e}")
            return None
        except Exception as e:
            print(f"Unexpected error getting player data: {e}")
            return None
    
    def get_player_data(self) -> Optional[Dict[str, Any]]:
        """
        Public method to get player data
        
        Returns:
            Player data dictionary or None if request fails
        """
        return self._get_player_data()
    
    def get_game_data(self) -> Optional[Dict[str, Any]]:
        """
        Get current game state data from the server
        
        Returns:
            Game data dictionary or None if request fails
        """
        try:
            url = f"{self.server_url}data"
            params = {"game": self.game_id, "id": self.player_id}
            print(f"Making game data request to {url} with params {params}")

            response = requests.get(url, params=params)
            response.raise_for_status()
            print(f"Game data response status: {response.status_code}, Response text: {response.text}")
            
            # Check if response is JSON or plain text
            content_type = response.headers.get('content-type', '')
            print(f"Content type: {content_type}")
            if 'application/json' in content_type:
                data = response.json()
                print(f"Parsed JSON data: {data}")
            else:
                # Handle plain text response (like "error: game not found")
                text_response = response.text.strip()
                print(f"Received plain text response: {text_response}")
                if "error: game not found" in text_response:
                    print("Error: game not found in plain text")
                    return {"error": "game not found", "message": text_response}
                # Try to parse as JSON in case it's valid JSON with different content-type
                try:
                    data = response.json()
                    print(f"Parsed JSON from text: {data}")
                except json.JSONDecodeError:
                    print(f"Unexpected response format: {text_response}")
                    return None

            # Handle the "error: game not found" case as in the JS client (if it's in JSON format)
            if isinstance(data, str) and "error: game not found" in data:
                print("Error: game not found in string data")
                return {"error": "game not found", "message": data}
            
            # If we get a string that's not an error, return None
            if isinstance(data, str):
                print(f"Unexpected string response: {data}")
                return None
            
            # At this point, data should be a dict
            if isinstance(data, dict):
                self.turn = data.get("turn", 0)
                
                # Call the update callback if provided
                if self.on_data_update:
                    self.on_data_update(data)
                
                
                # Check if game is over (someone has 0 cards)
                # Only check if the game has actually started (not in waiting state)
                game_started = self.is_game_started()
                if game_started is True:  # Only check win condition if game has started
                    num_cards = data.get("num_cards", [])
                    print(f"Checking win condition: num_cards={num_cards}")
                    for player_info in num_cards:
                        if len(player_info) >= 2 and player_info[1] == 0:  # [name, card_count]
                            self.game_over = True
                            if self.on_game_over:
                                self.on_game_over(player_info[0])  # winner name
                            break
                elif game_started is False:
                    print("Game is in waiting state, skipping win condition check")
                else:
                    # If we can't determine game state, still check win condition as fallback
                    num_cards = data.get("num_cards", [])
                    print(f"Checking win condition (fallback): num_cards={num_cards}")
                    for player_info in num_cards:
                        if len(player_info) >= 2 and player_info[1] == 0:  # [name, card_count]
                            self.game_over = True
                            if self.on_game_over:
                                self.on_game_over(player_info[0])  # winner name
                            break
                
                # Check if it's the player's turn
                if self.on_turn_change and self.player_turn is not None:
                    is_my_turn = (self.turn == self.player_turn)
                    self.on_turn_change(is_my_turn)
            
            return data
        except requests.exceptions.RequestException as e:
            print(f"Network error getting game data: {e}")
            return None
        except json.JSONDecodeError as e:
            print(f"JSON decode error getting game data: {e}")
            return None
        except Exception as e:
            print(f"Unexpected error getting game data: {e}")
            return None
    
    def start_polling(self):
        """
        Start the polling thread to continuously get game updates
        """
        if self.polling_active:
            print("Polling is already active")
            return
        
        self.polling_active = True
        self.polling_thread = threading.Thread(target=self._polling_loop, daemon=True)
        self.polling_thread.start()
        print("Polling started")
    
    def stop_polling(self):
        """
        Stop the polling thread
        """
        self.polling_active = False
        if self.polling_thread:
            self.polling_thread.join(timeout=1)  # Wait up to 1 second for thread to finish
        print("Polling stopped")
    
    def _polling_loop(self):
        """
        Internal polling loop that runs in a separate thread
        """
        while self.polling_active:
            if not self.game_over:
                result = self.get_game_data()
                # Handle "game not found" error - this could mean the game has ended or moved
                if result and isinstance(result, dict) and result.get("error") == "game not found":
                    print("Game not found during polling, checking if game has returned to lobby...")
                    # Check if the game has returned to lobby, which is a valid state
                    lobby_status = self.check_if_returned_to_lobby()
                    if lobby_status is True:
                        print("Game has returned to lobby, continuing to poll")
                        # Game is in lobby state, continue polling
                        pass
                    elif lobby_status is False:
                        print("Game is still running but player may have been removed")
                        # Game is still running but player might have been removed
                        # Don't attempt to rejoin automatically to avoid infinite loop
                        pass
                    else:
                        # Uncertain status, wait before next poll
                        print("Uncertain game status, waiting before next poll")
            time.sleep(self.poll_interval)
    
    def play_card(self, card: str) -> bool:
        """
        Play a card
        
        Args:
            card: The card to play (e.g., "R_7", "B_WILD")
            
        Returns:
            True if the request was successful, False otherwise
        """
        if self.game_over:
            print("Cannot play card: game is over")
            return False
        
        # Check if it's the player's turn
        current_data = self.get_game_data()
        if current_data and self.player_turn is not None:
            if self.turn != self.player_turn:
                print("Cannot play card: not your turn")
                return False
        
        try:
            url = f"{self.server_url}play"
            payload = {
                "game": self.game_id,
                "id": self.player_id,
                "card": card
            }
            
            response = requests.post(url, json=payload)
            response.raise_for_status()
            
            # Check if the response indicates game not found
            response_text = response.text.strip()
            if "error: game not found" in response_text:
                print("Cannot play card: game not found")
                return False
            elif response_text == "success":
                # Refresh game data after playing a card
                self.get_game_data()
                return True
            else:
                # For other responses, still consider it successful
                self.get_game_data()
                return True
        except requests.exceptions.RequestException as e:
            print(f"Network error playing card: {e}")
            return False
        except Exception as e:
            print(f"Unexpected error playing card: {e}")
            return False
    
    def draw_card(self) -> bool:
        """
        Draw a card from the deck
        
        Returns:
            True if the request was successful, False otherwise
        """
        if self.game_over:
            print("Cannot draw card: game is over")
            return False
        
        try:
            url = f"{self.server_url}draw"
            payload = {
                "game": self.game_id,
                "id": self.player_id
            }
            
            response = requests.post(url, json=payload)
            response.raise_for_status()
            
            # Check if the response indicates game not found
            response_text = response.text.strip()
            if "error: game not found" in response_text:
                print("Cannot draw card: game not found")
                return False
            elif response_text == "success":
                # Refresh game data after drawing a card
                self.get_game_data()
                return True
            else:
                # For other responses, still consider it successful
                self.get_game_data()
                return True
        except requests.exceptions.RequestException as e:
            print(f"Network error drawing card: {e}")
            return False
        except Exception as e:
            print(f"Unexpected error drawing card: {e}")
            return False
    
    def return_to_lobby(self) -> bool:
        """
        Return to the lobby (end the current game)
        
        Returns:
            True if the request was successful, False otherwise
        """
        try:
            url = f"{self.server_url}return"
            payload = {
                "game": self.game_id
            }
            
            response = requests.post(url, json=payload)
            response.raise_for_status()
            
            response_text = response.text.strip()
            if "error: game not found" in response_text:
                print("Cannot return to lobby: game not found")
                return False
            elif response_text == "success":
                # Stop polling since the game is ending
                self.stop_polling()
                return True
            else:
                # For other responses, still consider it successful
                self.stop_polling()
                return True
        except requests.exceptions.RequestException as e:
            print(f"Network error returning to lobby: {e}")
            return False
        except json.JSONDecodeError as e:
            print(f"JSON decode error returning to lobby: {e}")
            return False
        except Exception as e:
            print(f"Unexpected error returning to lobby: {e}")
            return False
    
    def check_if_returned_to_lobby(self) -> Optional[bool]:
        """
        Check if the game has returned to the lobby
        
        Returns:
            True if game has returned to lobby, False if still in game, None if error
        """
        try:
            url = f"{self.server_url}lobby"
            params = {"game": self.game_id}
            
            response = requests.get(url, params=params)
            response.raise_for_status()
            
            # Check if response is JSON or plain text
            content_type = response.headers.get('content-type', '')
            if 'application/json' in content_type:
                data = response.json()
                
                # Check for game start status (no means that the game has returned to lobby)
                if data.get("start") == "no":
                    return True
                else:
                    return False
            else:
                # Handle plain text response (like "error: game not found")
                text_response = response.text.strip()
                if "error: game not found" in text_response:
                    print("Error: game not found in lobby check")
                    return None
                # Try to parse as JSON in case it's valid JSON with different content-type
                try:
                    data = response.json()
                    if data.get("start") == "no":
                        return True
                    else:
                        return False
                except json.JSONDecodeError:
                    print(f"Unexpected response format in lobby check: {text_response}")
                    return None
        except requests.exceptions.RequestException as e:
            print(f"Network error checking lobby status: {e}")
            return None
        except json.JSONDecodeError as e:
            print(f"JSON decode error checking lobby status: {e}")
            return None
        except Exception as e:
            print(f"Unexpected error checking lobby status: {e}")
            return None
    
    def is_game_started(self) -> Optional[bool]:
        """
        Check if the game has started (not in waiting state)
        
        Returns:
            True if game has started, False if still in waiting room, None if error
        """
        try:
            url = f"{self.server_url}lobby"
            params = {"game": self.game_id}
            
            response = requests.get(url, params=params)
            response.raise_for_status()
            
            # Check if response is JSON or plain text
            content_type = response.headers.get('content-type', '')
            if 'application/json' in content_type:
                data = response.json()
                
                # Check for game start status (yes means game has started)
                if data.get("start") == "yes":
                    return True
                else:
                    return False
            else:
                # Handle plain text response (like "error: game not found")
                text_response = response.text.strip()
                if "error: game not found" in text_response:
                    print("Error: game not found in lobby check")
                    return None
                # Try to parse as JSON in case it's valid JSON with different content-type
                try:
                    data = response.json()
                    if data.get("start") == "yes":
                        return True
                    else:
                        return False
                except json.JSONDecodeError:
                    print(f"Unexpected response format in lobby check: {text_response}")
                    return None
        except requests.exceptions.RequestException as e:
            print(f"Network error checking game start status: {e}")
            return None
        except json.JSONDecodeError as e:
            print(f"JSON decode error checking game start status: {e}")
            return None
        except Exception as e:
            print(f"Unexpected error checking game start status: {e}")
            return None
    
    def set_on_data_update(self, callback: Callable[[Dict[str, Any]], None]):
        """
        Set callback function to be called when game data is updated
        
        Args:
            callback: Function that takes game data dict as parameter
        """
        self.on_data_update = callback
    
    def set_on_game_over(self, callback: Callable[[str], None]):
        """
        Set callback function to be called when game ends
        
        Args:
            callback: Function that takes winner name as parameter
        """
        self.on_game_over = callback
    
    def set_on_turn_change(self, callback: Callable[[bool], None]):
        """
        Set callback function to be called when turn changes
        
        Args:
            callback: Function that takes boolean (is_my_turn) as parameter
        """
        self.on_turn_change = callback
    
    def get_current_player_turn(self) -> int:
        """
        Get the current turn number
        
        Returns:
            Current turn number
        """
        return self.turn
    
    def is_my_turn(self) -> bool:
        """
        Check if it's currently the player's turn
        
        Returns:
            True if it's the player's turn, False otherwise
        """
        return self.turn == self.player_turn if self.player_turn is not None else False
    
    def is_game_over(self) -> bool:
        """
        Check if the game is over
        
        Returns:
            True if game is over, False otherwise
        """
        return self.game_over

    def _safe_json_or_text_response(self, response: requests.Response) -> Optional[Union[Dict[str, Any], str]]:
        """
        Safely parse response as JSON or return text if it's not valid JSON.
        Check content type and try to parse JSON, but handle plain text responses gracefully.
        Properly handles empty responses, HTML error pages, and other edge cases.
        
        Args:
            response: The requests.Response object to parse
            
        Returns:
            Parsed JSON dict, plain text string, or None if there's an error
        """
        try:
            # Check if response text is empty
            if not response.text or response.text.strip() == '':
                print("Empty response received")
                return None
            
            # Check content type first
            content_type = response.headers.get('content-type', '').lower()
            
            # If content type indicates JSON, try to parse it
            if 'application/json' in content_type:
                try:
                    return response.json()
                except json.JSONDecodeError:
                    # Even if content-type says JSON, it might not be valid
                    pass
            
            # Get the text response
            text_response = response.text.strip()
            
            # Check if it looks like HTML (starts with < and ends with >)
            if text_response.startswith('<') and '>' in text_response:
                print(f"HTML response received instead of JSON: {text_response[:100]}...")
                return text_response
            
            # Try to parse as JSON
            try:
                return json.loads(text_response)
            except json.JSONDecodeError:
                # Return the plain text if it's not valid JSON
                return text_response
                
        except json.JSONDecodeError as e:
            print(f"JSON decode error: {e}, response text: {response.text[:200] if response.text else 'Empty response'}")
            return None
        except Exception as e:
            print(f"Unexpected error parsing response: {e}")
            return None

    def create_game(self, player_name: str) -> Optional[Dict[str, Any]]:
        """
        Create a new game with the given player name
        
        Args:
            player_name: The name of the player creating the game
            
        Returns:
            Dictionary containing game_id and player_id, or None if request fails
        """
        try:
            url = f"{self.server_url}create"
            payload = {"name": player_name}
            
            print(f"Creating game for player: {player_name}")
            response = requests.post(url, json=payload)
            response.raise_for_status()
            
            result = self._safe_json_or_text_response(response)
            print(f"Game creation response: {result}")
            
            # Handle plain text error responses
            if isinstance(result, str):
                if "error:" in result.lower():
                    print(f"Server error creating game: {result}")
                    return None
                # If it's a string but not an error, try to parse it as JSON
                try:
                    parsed_result = json.loads(result)
                    return parsed_result
                except json.JSONDecodeError:
                    print(f"Unexpected string response creating game: {result}")
                    return None
            
            return result
        except requests.exceptions.RequestException as e:
            print(f"Network error creating game: {e}")
            return None
        except Exception as e:
            print(f"Unexpected error creating game: {e}")
            return None

    def join_game(self, player_name: str, game_id: str) -> Optional[Dict[str, Any]]:
        """
        Join an existing game with the given player name and game ID
        
        Args:
            player_name: The name of the player joining the game
            game_id: The ID of the game to join
            
        Returns:
            Dictionary containing game_id and player_id, or None if request fails
        """
        try:
            url = f"{self.server_url}join"
            payload = {"name": player_name, "game": game_id}
            
            print(f"Joining game {game_id} for player: {player_name}")
            response = requests.post(url, json=payload)
            response.raise_for_status()
            
            result = self._safe_json_or_text_response(response)
            print(f"Game join response: {result}")
            
            # Handle plain text error responses
            if isinstance(result, str):
                if "error:" in result.lower():
                    print(f"Server error joining game: {result}")
                    return None
                # If it's a string but not an error, try to parse it as JSON
                try:
                    parsed_result = json.loads(result)
                    return parsed_result
                except json.JSONDecodeError:
                    print(f"Unexpected string response joining game: {result}")
                    return None
            
            return result
        except requests.exceptions.RequestException as e:
            print(f"Network error joining game: {e}")
            return None
        except Exception as e:
            print(f"Unexpected error joining game: {e}")
            return None


# Example usage:
if __name__ == "__main__":
    # Example of how to use the GameClient
    # Prompt for player name and optionally game_id
    player_name = input("Enter your player name: ").strip()
    game_id_input = input("Enter game ID (or press Enter to create a new game): ").strip()
    
    # Create client instance - if game_id is not provided, it will create a new game
    if game_id_input:
        # If a game ID was provided, we'll need to get a player ID by joining
        # For this example, we'll create the client without a player_id, 
        # which will trigger the creation of a new game
        print("Note: In this implementation, if you want to join an existing game, you need to call join_game method separately.")
        client = GameClient(player_name, game_id=game_id_input)
    else:
        # Create a new game
        client = GameClient(player_name)
    
    # Define callback functions
    def on_data_update(data):
        print(f"Game data updated: {data}")
        player_cards = data.get("player_cards", [])
        print(f"You have {len(player_cards)} cards")
        top_card = data.get("top_card")
        print(f"Top card: {top_card}")
    
    def on_game_over(winner_name):
        print(f"Game over! {winner_name} won!")
    
    def on_turn_change(is_my_turn):
        if is_my_turn:
            print("It's your turn!")
        else:
            print("It's not your turn")
    
    # Set callbacks
    client.set_on_data_update(on_data_update)
    client.set_on_game_over(on_game_over)
    client.set_on_turn_change(on_turn_change)
    
    # Start polling for updates
    client.start_polling()
    
    # Example actions (these would typically be called based on user input)
    # client.play_card("R_7")  # Play a red 7
    # client.draw_card()       # Draw a card
    # client.return_to_lobby() # Return to lobby
    
    try:
        # Keep the program running to receive updates
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping client...")
        client.stop_polling()