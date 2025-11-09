import json

DEFAULT_CONFIG = {
    'time_horizon': 1440,  # 24 hours in minutes
    'split_threshold': 20,  # Number of tasks before dividing
    'sort_key': 'priority_arrival',  # Sorting strategy
    'time_block_size': 240,  # Time block size for D&C (4 hours)
}


def load_config(config_file=None):
    """
    Load configuration from file or use defaults
    
    Args:
        config_file (str): Path to config JSON file
        
    Returns:
        dict: Configuration parameters
    """
    config = DEFAULT_CONFIG.copy()
    
    if config_file:
        try:
            with open(config_file, 'r') as f:
                user_config = json.load(f)
                config.update(user_config)
        except FileNotFoundError:
            print(f"Config file {config_file} not found. Using defaults.")
        except json.JSONDecodeError:
            print(f"Error parsing {config_file}. Using defaults.")
    
    return config
