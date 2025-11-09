def calculate_average_wait_time(scheduled_tasks):
    """
    Calculate average wait time for scheduled tasks
    
    Wait time = scheduled_start - arrival_time
    
    Args:
        scheduled_tasks (list): List of scheduled Task objects
        
    Returns:
        float: Average wait time in minutes
    """
    if not scheduled_tasks:
        return 0.0
    
    wait_times = [task.get_wait_time() for task in scheduled_tasks if task.get_wait_time() is not None]
    
    if not wait_times:
        return 0.0
    
    return sum(wait_times) / len(wait_times)


def calculate_resource_utilization(resources, time_horizon):
    """
    Calculate resource utilization percentage
    
    Args:
        resources (list): List of Resource objects with schedules
        time_horizon (int): Total time period
        
    Returns:
        dict: Utilization per resource type
    """
    utilization_by_type = {}
    
    # Group resources by type
    resource_types = {}
    for resource in resources:
        if resource.resource_type not in resource_types:
            resource_types[resource.resource_type] = []
        resource_types[resource.resource_type].append(resource)
    
    # Calculate average utilization per type
    for resource_type, type_resources in resource_types.items():
        utilizations = [r.get_utilization(time_horizon) for r in type_resources]
        avg_util = sum(utilizations) / len(utilizations) if utilizations else 0.0
        utilization_by_type[resource_type] = avg_util
    
    return utilization_by_type


def print_schedule_summary(schedule, resources):
    """
    Print a summary of the schedule
    
    Args:
        schedule (dict): Schedule results
        resources (list): List of Resource objects
    """
    print("\n" + "="*70)
    print("HOSPITAL SCHEDULING SYSTEM - SUMMARY")
    print("="*70)
    
    metrics = schedule.get('metrics', {})
    print(f"\n{'OVERALL STATISTICS':^70}")
    print("-"*70)
    print(f"Total Tasks:              {metrics.get('total_tasks', 0)}")
    print(f"Successfully Scheduled:   {metrics.get('scheduled_count', 0)}")
    print(f"Deferred/Unscheduled:     {metrics.get('deferred_count', 0)}")
    print(f"Success Rate:             {(metrics.get('scheduled_count', 0) / max(1, metrics.get('total_tasks', 1)) * 100):.1f}%")
    print(f"\nAverage Wait Time:        {metrics.get('avg_wait_time', 0):.2f} minutes")
    print(f"Overall Utilization:      {metrics.get('resource_utilization', 0):.2f}%")
    
    # Utilization by resource type
    util_by_type = metrics.get('utilization_by_type', {})
    if util_by_type:
        print(f"\n{'RESOURCE UTILIZATION BY TYPE':^70}")
        print("-"*70)
        for resource_type, util in sorted(util_by_type.items()):
            print(f"{resource_type:<25} {util:>6.2f}%")
    
    # Show sample of scheduled tasks
    scheduled_tasks = schedule.get('scheduled_tasks', [])
    if scheduled_tasks:
        print(f"\n{'SAMPLE SCHEDULED TASKS (First 5)':^70}")
        print("-"*70)
        print(f"{'Task ID':<10} {'Priority':<10} {'Arrival':<10} {'Start':<10} {'End':<10} {'Wait':<10}")
        print("-"*70)
        for task in scheduled_tasks[:5]:
            print(f"{task.task_id:<10} {task.priority:<10} {task.arrival_time:<10} "
                  f"{task.scheduled_start:<10} {task.scheduled_end:<10} {task.get_wait_time():<10}")
    
    # Show deferred tasks
    deferred_tasks = schedule.get('deferred_tasks', [])
    if deferred_tasks:
        print(f"\n{'DEFERRED TASKS':^70}")
        print("-"*70)
        for task in deferred_tasks[:5]:
            print(f"Task {task.task_id} (Priority: {task.priority}, Arrival: {task.arrival_time}, "
                  f"Duration: {task.duration})")
        if len(deferred_tasks) > 5:
            print(f"... and {len(deferred_tasks) - 5} more")
    
    print("\n" + "="*70 + "\n")
