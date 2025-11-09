def greedy_allocate(tasks, resources, config):
    """
    Greedy allocation algorithm for scheduling tasks
    
    For each task (in sorted order), assign to the resource that:
    - Meets required resource constraints
    - Becomes available soonest
    
    Args:
        tasks (list): Sorted list of Task objects
        resources (list): List of Resource objects
        config (dict): Configuration parameters
        
    Returns:
        dict: Schedule results with assigned tasks and metrics
    """
    scheduled_tasks = []
    deferred_tasks = []
    time_horizon = config.get('time_horizon', 1440)  # Default: 24 hours in minutes
    
    for task in tasks:
        # Get all required resource types for this task
        resource_allocations = {}
        can_schedule = True
        earliest_start = task.arrival_time
        
        # For each required resource type, find best available resource
        for resource_type, quantity in task.required_resources.items():
            # Find all resources of this type
            matching_resources = [r for r in resources if r.resource_type == resource_type]
            
            if not matching_resources:
                can_schedule = False
                break
            
            # Find the resource that becomes available earliest
            best_resource, start_time = _find_best_resource_of_type(
                task, matching_resources, earliest_start, time_horizon
            )
            
            if best_resource is None:
                can_schedule = False
                break
            
            resource_allocations[resource_type] = (best_resource, start_time)
            # Update earliest start to accommodate all resources
            earliest_start = max(earliest_start, start_time)
        
        # If all resources can be allocated, schedule the task
        if can_schedule and resource_allocations:
            # Verify all resources are still available at the final start time
            final_allocations = {}
            all_available = True
            
            for resource_type, (resource, _) in resource_allocations.items():
                if resource.is_available(earliest_start, earliest_start + task.duration):
                    final_allocations[resource_type] = resource
                else:
                    # Re-find available slot
                    matching_resources = [r for r in resources if r.resource_type == resource_type]
                    best_resource, new_start = _find_best_resource_of_type(
                        task, matching_resources, earliest_start, time_horizon
                    )
                    if best_resource:
                        earliest_start = max(earliest_start, new_start)
                        final_allocations[resource_type] = best_resource
                    else:
                        all_available = False
                        break
            
            if all_available and earliest_start + task.duration <= time_horizon:
                # Assign task to all resources
                for resource_type, resource in final_allocations.items():
                    resource.assign_task(task, earliest_start)
                    task.assigned_resources[resource_type] = resource.resource_id
                
                task.scheduled_start = earliest_start
                task.scheduled_end = earliest_start + task.duration
                scheduled_tasks.append(task)
            else:
                deferred_tasks.append(task)
        else:
            deferred_tasks.append(task)
    
    return {
        'scheduled_tasks': scheduled_tasks,
        'deferred_tasks': deferred_tasks,
        'metrics': _calculate_metrics(scheduled_tasks, deferred_tasks, resources, config)
    }


def _find_best_resource_of_type(task, resources, earliest_start, time_horizon):
    """
    Find the best resource of a specific type for a task
    
    Args:
        task (Task): Task to schedule
        resources (list): Resources of the required type
        earliest_start (int): Earliest possible start time
        time_horizon (int): Maximum time for scheduling
        
    Returns:
        tuple: (best_resource, start_time) or (None, None)
    """
    best_resource = None
    best_start_time = None
    
    for resource in resources:
        # Find when this resource becomes available
        start_time = resource.get_next_available_time(earliest_start, task.duration)
        
        if start_time is not None and start_time + task.duration <= time_horizon:
            # This resource can accommodate the task
            if best_start_time is None or start_time < best_start_time:
                best_resource = resource
                best_start_time = start_time
    
    return best_resource, best_start_time


def _calculate_metrics(scheduled_tasks, deferred_tasks, resources, config):
    """
    Calculate scheduling metrics
    
    Args:
        scheduled_tasks (list): Successfully scheduled tasks
        deferred_tasks (list): Tasks that couldn't be scheduled
        resources (list): List of resources
        config (dict): Configuration
        
    Returns:
        dict: Metrics including wait time, utilization, etc.
    """
    from utils.metrics import calculate_average_wait_time, calculate_resource_utilization
    
    total_tasks = len(scheduled_tasks) + len(deferred_tasks)
    avg_wait = calculate_average_wait_time(scheduled_tasks)
    utilization = calculate_resource_utilization(resources, config['time_horizon'])
    
    # Calculate average utilization
    avg_utilization = sum(utilization.values()) / len(utilization) if utilization else 0.0
    
    return {
        'total_tasks': total_tasks,
        'scheduled_count': len(scheduled_tasks),
        'deferred_count': len(deferred_tasks),
        'avg_wait_time': avg_wait,
        'resource_utilization': avg_utilization,
        'utilization_by_type': utilization
    }
