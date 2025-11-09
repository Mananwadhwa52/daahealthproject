def divide_and_conquer_schedule(tasks, resources, config):
    """
    Main divide & conquer scheduling algorithm
    
    Divides tasks into manageable blocks, schedules each block recursively,
    then merges results.
    
    Args:
        tasks (list): Sorted list of Task objects
        resources (list): List of Resource objects
        config (dict): Configuration parameters (time_horizon, split_threshold)
        
    Returns:
        dict: Schedule results with metrics
    """
    split_threshold = config.get('split_threshold', 20)
    
    if len(tasks) <= split_threshold:
        # Base case: use greedy allocator
        from algorithms.greedy_allocator import greedy_allocate
        return greedy_allocate(tasks, resources, config)
    
    # Divide: split tasks into blocks
    blocks = _divide_tasks(tasks, config)
    
    # Conquer: schedule each block with updated resource states
    all_scheduled = []
    all_deferred = []
    
    for block in blocks:
        if not block:
            continue
        
        block_schedule = divide_and_conquer_schedule(block, resources, config)
        all_scheduled.extend(block_schedule.get('scheduled_tasks', []))
        all_deferred.extend(block_schedule.get('deferred_tasks', []))
    
    # Merge: combine results
    final_schedule = {
        'scheduled_tasks': all_scheduled,
        'deferred_tasks': all_deferred,
        'metrics': _calculate_combined_metrics(all_scheduled, all_deferred, resources, config)
    }
    
    return final_schedule


def _divide_tasks(tasks, config):
    """
    Divide tasks into blocks based on time windows or task count
    
    Args:
        tasks (list): List of Task objects
        config (dict): Configuration parameters
        
    Returns:
        list: List of task blocks (each block is a list of tasks)
    """
    time_block_size = config.get('time_block_size', 240)  # Default: 4 hours
    
    # Group tasks by time blocks based on arrival time
    blocks = []
    current_block = []
    current_block_start = 0
    
    for task in tasks:
        task_block = task.arrival_time // time_block_size
        
        if task_block * time_block_size != current_block_start and current_block:
            blocks.append(current_block)
            current_block = []
            current_block_start = task_block * time_block_size
        
        current_block.append(task)
    
    if current_block:
        blocks.append(current_block)
    
    # If only one block or no blocks, split by count
    if len(blocks) <= 1 and tasks:
        mid = len(tasks) // 2
        blocks = [tasks[:mid], tasks[mid:]]
    
    return blocks


def _calculate_combined_metrics(scheduled_tasks, deferred_tasks, resources, config):
    """
    Calculate metrics for combined schedule
    
    Args:
        scheduled_tasks (list): All scheduled tasks
        deferred_tasks (list): All deferred tasks
        resources (list): List of resources
        config (dict): Configuration
        
    Returns:
        dict: Combined metrics
    """
    from utils.metrics import calculate_average_wait_time, calculate_resource_utilization
    
    total_tasks = len(scheduled_tasks) + len(deferred_tasks)
    avg_wait = calculate_average_wait_time(scheduled_tasks)
    utilization = calculate_resource_utilization(resources, config['time_horizon'])
    
    # Calculate average utilization across all resources
    avg_utilization = sum(utilization.values()) / len(utilization) if utilization else 0.0
    
    return {
        'total_tasks': total_tasks,
        'scheduled_count': len(scheduled_tasks),
        'deferred_count': len(deferred_tasks),
        'avg_wait_time': avg_wait,
        'resource_utilization': avg_utilization,
        'utilization_by_type': utilization
    }
