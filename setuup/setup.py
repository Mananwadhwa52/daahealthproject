
#!/usr/bin/env python3
"""
Hospital Scheduler - Automated Setup Script
This script automatically creates the complete project structure and extracts all code.
"""

import os
import sys

# File contents dictionary
FILES = {
    'models/__init__.py': '',
    'algorithms/__init__.py': '',
    'utils/__init__.py': '',
    
    'models/task.py': '''class Task:
    """
    Represents a hospital task (surgery, diagnostic, admission, etc.)
    
    Attributes:
        task_id (str): Unique identifier
        arrival_time (int): Time when task becomes available (minutes from day start)
        duration (int): Time required to complete task (minutes)
        priority (int): Priority level (higher = more urgent)
        required_resources (dict): Resources needed {resource_type: quantity}
    """
    
    def __init__(self, task_id, arrival_time, duration, priority, required_resources):
        self.task_id = task_id
        self.arrival_time = arrival_time
        self.duration = duration
        self.priority = priority
        self.required_resources = required_resources if isinstance(required_resources, dict) else {}
        self.scheduled_start = None
        self.scheduled_end = None
        self.assigned_resources = {}
    
    def __repr__(self):
        return f"Task({self.task_id}, priority={self.priority}, arrival={self.arrival_time})"
    
    def get_sort_key(self):
        """Returns tuple for sorting: (-priority, arrival_time)"""
        return (-self.priority, self.arrival_time)
    
    def get_wait_time(self):
        """Calculate wait time if task is scheduled"""
        if self.scheduled_start is not None:
            return max(0, self.scheduled_start - self.arrival_time)
        return None
    
    def is_scheduled(self):
        """Check if task has been scheduled"""
        return self.scheduled_start is not None
''',

    'models/resource.py': '''class Resource:
    """
    Represents a hospital resource (room, equipment, staff)
    
    Attributes:
        resource_id (str): Unique identifier
        resource_type (str): Type of resource (e.g., 'OR', 'CT_Scanner', 'Surgeon')
        availability_windows (list): List of (start, end) tuples for available times
        maintenance_windows (list): List of (start, end) tuples for maintenance
        capacity (int): Number of concurrent tasks this resource can handle
    """
    
    def __init__(self, resource_id, resource_type, availability_windows, 
                 maintenance_windows=None, capacity=1):
        self.resource_id = resource_id
        self.resource_type = resource_type
        self.availability_windows = availability_windows if availability_windows else [(0, 1440)]
        self.maintenance_windows = maintenance_windows or []
        self.capacity = capacity
        self.schedule = []  # List of (start, end, task_id) tuples
    
    def __repr__(self):
        return f"Resource({self.resource_id}, type={self.resource_type})"
    
    def is_available(self, start_time, end_time):
        """Check if resource is available during [start_time, end_time]"""
        # Check if time falls within availability windows
        in_availability = False
        for avail_start, avail_end in self.availability_windows:
            if start_time >= avail_start and end_time <= avail_end:
                in_availability = True
                break
        
        if not in_availability:
            return False
        
        # Check if time conflicts with maintenance
        for maint_start, maint_end in self.maintenance_windows:
            if not (end_time <= maint_start or start_time >= maint_end):
                return False
        
        # Check if capacity allows for this task
        concurrent_tasks = 0
        for sched_start, sched_end, _ in self.schedule:
            if not (end_time <= sched_start or start_time >= sched_end):
                concurrent_tasks += 1
        
        return concurrent_tasks < self.capacity
    
    def get_next_available_time(self, current_time, duration):
        """Find the next time slot when resource can accommodate a task"""
        # Try each availability window
        for avail_start, avail_end in self.availability_windows:
            # Start at max of current_time and availability start
            search_start = max(current_time, avail_start)
            
            # Can't fit if duration exceeds window
            if search_start + duration > avail_end:
                continue
            
            # Try to find a slot in this window
            candidate_time = search_start
            
            while candidate_time + duration <= avail_end:
                # Check if this slot is available
                if self._is_slot_free(candidate_time, candidate_time + duration):
                    return candidate_time
                
                # Move to end of next conflicting event
                next_conflict = self._find_next_conflict_end(candidate_time)
                if next_conflict:
                    candidate_time = next_conflict
                else:
                    # No conflicts found, slot should be free
                    return candidate_time
        
        return None
    
    def _is_slot_free(self, start_time, end_time):
        """Check if a specific time slot is free"""
        # Check maintenance windows
        for maint_start, maint_end in self.maintenance_windows:
            if not (end_time <= maint_start or start_time >= maint_end):
                return False
        
        # Check scheduled tasks and capacity
        concurrent_tasks = 0
        for sched_start, sched_end, _ in self.schedule:
            if not (end_time <= sched_start or start_time >= sched_end):
                concurrent_tasks += 1
        
        return concurrent_tasks < self.capacity
    
    def _find_next_conflict_end(self, start_time):
        """Find the end time of the next conflicting event"""
        conflict_ends = []
        
        # Check maintenance windows
        for maint_start, maint_end in self.maintenance_windows:
            if maint_start <= start_time < maint_end:
                conflict_ends.append(maint_end)
        
        # Check scheduled tasks
        for sched_start, sched_end, _ in self.schedule:
            if sched_start <= start_time < sched_end:
                conflict_ends.append(sched_end)
        
        return min(conflict_ends) if conflict_ends else None
    
    def assign_task(self, task, start_time):
        """Assign a task to this resource at specified start time"""
        end_time = start_time + task.duration
        self.schedule.append((start_time, end_time, task.task_id))
        # Keep schedule sorted for easier conflict checking
        self.schedule.sort(key=lambda x: x[0])
    
    def get_utilization(self, time_horizon):
        """Calculate utilization percentage for this resource"""
        if not self.schedule:
            return 0.0
        
        total_busy_time = sum(end - start for start, end, _ in self.schedule)
        
        # Calculate total available time
        total_available = 0
        for avail_start, avail_end in self.availability_windows:
            window_time = min(avail_end, time_horizon) - avail_start
            total_available += max(0, window_time)
        
        # Subtract maintenance time
        for maint_start, maint_end in self.maintenance_windows:
            if maint_start < time_horizon:
                maint_time = min(maint_end, time_horizon) - maint_start
                total_available -= maint_time
        
        if total_available <= 0:
            return 0.0
        
        return min(100.0, (total_busy_time / total_available) * 100)
''',

    'algorithms/sorting.py': '''def merge_sort(tasks, key_func=None):
    """
    Divide & Conquer merge sort implementation for tasks
    
    Args:
        tasks (list): List of Task objects to sort
        key_func (callable): Function to extract sort key from Task
        
    Returns:
        list: Sorted list of tasks
    """
    if key_func is None:
        key_func = lambda task: task.get_sort_key()
    
    if len(tasks) <= 1:
        return tasks
    
    # Divide
    mid = len(tasks) // 2
    left = merge_sort(tasks[:mid], key_func)
    right = merge_sort(tasks[mid:], key_func)
    
    # Conquer (merge)
    return _merge(left, right, key_func)


def _merge(left, right, key_func):
    """
    Merge two sorted lists of tasks
    
    Args:
        left (list): Sorted list of tasks
        right (list): Sorted list of tasks
        key_func (callable): Function to extract sort key
        
    Returns:
        list: Merged sorted list
    """
    result = []
    i = j = 0
    
    while i < len(left) and j < len(right):
        if key_func(left[i]) <= key_func(right[j]):
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1
    
    # Add remaining elements
    result.extend(left[i:])
    result.extend(right[j:])
    
    return result
''',

    'algorithms/divide_and_conquer.py': '''def divide_and_conquer_schedule(tasks, resources, config):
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
''',

    'algorithms/greedy_allocator.py': '''def greedy_allocate(tasks, resources, config):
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
''',

    'utils/data_loader.py': '''import csv
import json
import ast
from models.task import Task
from models.resource import Resource


def load_tasks_from_csv(filepath):
    """
    Load tasks from CSV file
    
    Expected columns: task_id, arrival_time, duration, priority, required_resources
    
    Args:
        filepath (str): Path to CSV file
        
    Returns:
        list: List of Task objects
    """
    tasks = []
    
    try:
        with open(filepath, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Parse required_resources from string representation of dict
                required_resources = {}
                if row.get('required_resources'):
                    try:
                        required_resources = ast.literal_eval(row['required_resources'])
                    except:
                        # Try JSON parsing as fallback
                        try:
                            required_resources = json.loads(row['required_resources'])
                        except:
                            print(f"Warning: Could not parse required_resources for task {row['task_id']}")
                
                task = Task(
                    task_id=row['task_id'],
                    arrival_time=int(row['arrival_time']),
                    duration=int(row['duration']),
                    priority=int(row['priority']),
                    required_resources=required_resources
                )
                tasks.append(task)
    except FileNotFoundError:
        print(f"Warning: File {filepath} not found. Using sample data.")
        return _generate_sample_tasks()
    
    return tasks


def load_resources_from_csv(filepath):
    """
    Load resources from CSV file
    
    Expected columns: resource_id, resource_type, availability_start, 
                      availability_end, maintenance_windows, capacity
    
    Args:
        filepath (str): Path to CSV file
        
    Returns:
        list: List of Resource objects
    """
    resources = []
    
    try:
        with open(filepath, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Parse availability windows
                avail_start = int(row.get('availability_start', 0))
                avail_end = int(row.get('availability_end', 1440))
                availability_windows = [(avail_start, avail_end)]
                
                # Parse maintenance windows
                maintenance_windows = []
                if row.get('maintenance_windows'):
                    try:
                        maintenance_windows = ast.literal_eval(row['maintenance_windows'])
                    except:
                        pass
                
                capacity = int(row.get('capacity', 1))
                
                resource = Resource(
                    resource_id=row['resource_id'],
                    resource_type=row['resource_type'],
                    availability_windows=availability_windows,
                    maintenance_windows=maintenance_windows,
                    capacity=capacity
                )
                resources.append(resource)
    except FileNotFoundError:
        print(f"Warning: File {filepath} not found. Using sample data.")
        return _generate_sample_resources()
    
    return resources


def _generate_sample_tasks():
    """Generate sample tasks for demonstration"""
    return [
        Task('T001', 60, 120, 5, {'OR': 1, 'Surgeon': 1, 'Nurse': 2}),
        Task('T002', 90, 60, 3, {'CT_Scanner': 1, 'Radiologist': 1}),
        Task('T003', 120, 90, 4, {'OR': 1, 'Surgeon': 1, 'Nurse': 2}),
        Task('T004', 150, 45, 2, {'X_Ray': 1, 'Technician': 1}),
        Task('T005', 180, 30, 5, {'ER_Bed': 1, 'Doctor': 1}),
        Task('T006', 200, 75, 3, {'MRI': 1, 'Radiologist': 1}),
        Task('T007', 240, 120, 4, {'OR': 1, 'Surgeon': 1, 'Nurse': 2}),
        Task('T008', 270, 50, 2, {'Lab': 1, 'Technician': 1}),
    ]


def _generate_sample_resources():
    """Generate sample resources for demonstration"""
    return [
        Resource('OR1', 'OR', [(0, 1440)], [], 1),
        Resource('OR2', 'OR', [(0, 1440)], [(600, 660)], 1),
        Resource('CT1', 'CT_Scanner', [(480, 1200)], [], 1),
        Resource('MRI1', 'MRI', [(420, 1140)], [], 1),
        Resource('XR1', 'X_Ray', [(0, 1440)], [], 1),
        Resource('ER1', 'ER_Bed', [(0, 1440)], [], 1),
        Resource('LAB1', 'Lab', [(0, 1440)], [], 1),
        Resource('S1', 'Surgeon', [(480, 1080)], [], 1),
        Resource('S2', 'Surgeon', [(540, 1200)], [], 1),
        Resource('N1', 'Nurse', [(0, 1440)], [], 2),
        Resource('N2', 'Nurse', [(480, 1200)], [], 2),
        Resource('D1', 'Doctor', [(0, 1440)], [], 1),
        Resource('R1', 'Radiologist', [(480, 1200)], [], 1),
        Resource('T1', 'Technician', [(0, 1440)], [], 1),
    ]


def export_schedule_to_csv(schedule, filepath):
    """
    Export schedule results to CSV
    
    Args:
        schedule (dict): Schedule results from scheduling algorithm
        filepath (str): Output CSV file path
    """
    try:
        with open(filepath, 'w', newline='') as f:
            fieldnames = ['task_id', 'priority', 'arrival_time', 'scheduled_start', 
                         'scheduled_end', 'duration', 'wait_time', 'assigned_resources']
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            
            writer.writeheader()
            for task in schedule.get('scheduled_tasks', []):
                writer.writerow({
                    'task_id': task.task_id,
                    'priority': task.priority,
                    'arrival_time': task.arrival_time,
                    'scheduled_start': task.scheduled_start,
                    'scheduled_end': task.scheduled_end,
                    'duration': task.duration,
                    'wait_time': task.get_wait_time(),
                    'assigned_resources': json.dumps(task.assigned_resources)
                })
        
        print(f"Schedule exported successfully to {filepath}")
    except Exception as e:
        print(f"Error exporting schedule: {e}")
''',

    'utils/metrics.py': '''def calculate_average_wait_time(scheduled_tasks):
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
    print("\\n" + "="*70)
    print("HOSPITAL SCHEDULING SYSTEM - SUMMARY")
    print("="*70)
    
    metrics = schedule.get('metrics', {})
    print(f"\\n{'OVERALL STATISTICS':^70}")
    print("-"*70)
    print(f"Total Tasks:              {metrics.get('total_tasks', 0)}")
    print(f"Successfully Scheduled:   {metrics.get('scheduled_count', 0)}")
    print(f"Deferred/Unscheduled:     {metrics.get('deferred_count', 0)}")
    print(f"Success Rate:             {(metrics.get('scheduled_count', 0) / max(1, metrics.get('total_tasks', 1)) * 100):.1f}%")
    print(f"\\nAverage Wait Time:        {metrics.get('avg_wait_time', 0):.2f} minutes")
    print(f"Overall Utilization:      {metrics.get('resource_utilization', 0):.2f}%")
    
    # Utilization by resource type
    util_by_type = metrics.get('utilization_by_type', {})
    if util_by_type:
        print(f"\\n{'RESOURCE UTILIZATION BY TYPE':^70}")
        print("-"*70)
        for resource_type, util in sorted(util_by_type.items()):
            print(f"{resource_type:<25} {util:>6.2f}%")
    
    # Show sample of scheduled tasks
    scheduled_tasks = schedule.get('scheduled_tasks', [])
    if scheduled_tasks:
        print(f"\\n{'SAMPLE SCHEDULED TASKS (First 5)':^70}")
        print("-"*70)
        print(f"{'Task ID':<10} {'Priority':<10} {'Arrival':<10} {'Start':<10} {'End':<10} {'Wait':<10}")
        print("-"*70)
        for task in scheduled_tasks[:5]:
            print(f"{task.task_id:<10} {task.priority:<10} {task.arrival_time:<10} "
                  f"{task.scheduled_start:<10} {task.scheduled_end:<10} {task.get_wait_time():<10}")
    
    # Show deferred tasks
    deferred_tasks = schedule.get('deferred_tasks', [])
    if deferred_tasks:
        print(f"\\n{'DEFERRED TASKS':^70}")
        print("-"*70)
        for task in deferred_tasks[:5]:
            print(f"Task {task.task_id} (Priority: {task.priority}, Arrival: {task.arrival_time}, "
                  f"Duration: {task.duration})")
        if len(deferred_tasks) > 5:
            print(f"... and {len(deferred_tasks) - 5} more")
    
    print("\\n" + "="*70 + "\\n")
''',

    'config.py': '''import json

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
''',

    'main.py': '''from algorithms.sorting import merge_sort
from algorithms.divide_and_conquer import divide_and_conquer_schedule
from utils.data_loader import load_tasks_from_csv, load_resources_from_csv, export_schedule_to_csv
from utils.metrics import print_schedule_summary, calculate_average_wait_time, calculate_resource_utilization
from config import load_config
import os


def main():
    """
    Main entry point for Hospital Resource & Task Scheduling System
    """
    print("\\n" + "="*70)
    print("HOSPITAL RESOURCE & TASK SCHEDULING SYSTEM")
    print("="*70)
    
    # 1. Load configuration
    config = load_config()
    print(f"\\n{'CONFIGURATION':^70}")
    print("-"*70)
    print(f"Time Horizon:        {config['time_horizon']} minutes ({config['time_horizon']/60:.1f} hours)")
    print(f"Split Threshold:     {config['split_threshold']} tasks")
    print(f"Time Block Size:     {config['time_block_size']} minutes ({config['time_block_size']/60:.1f} hours)")
    
    # 2. Load tasks and resources
    print(f"\\n{'DATA LOADING':^70}")
    print("-"*70)
    tasks = load_tasks_from_csv('data/tasks.csv')
    resources = load_resources_from_csv('data/resources.csv')
    print(f"✓ Loaded {len(tasks)} tasks")
    print(f"✓ Loaded {len(resources)} resources")
    
    # Display task statistics
    if tasks:
        priorities = [t.priority for t in tasks]
        print(f"\\nTask Priority Range: {min(priorities)} to {max(priorities)}")
        print(f"Total Required Duration: {sum(t.duration for t in tasks)} minutes")
    
    # Display resource statistics
    if resources:
        resource_types = {}
        for r in resources:
            resource_types[r.resource_type] = resource_types.get(r.resource_type, 0) + 1
        print(f"\\nResource Types: {len(resource_types)}")
        for rtype, count in sorted(resource_types.items()):
            print(f"  - {rtype}: {count}")
    
    # 3. Sort tasks using merge sort
    print(f"\\n{'SORTING PHASE':^70}")
    print("-"*70)
    print("Applying merge sort (divide & conquer)...")
    sorted_tasks = merge_sort(tasks)
    print(f"✓ Tasks sorted by priority and arrival time")
    
    # Show top priority tasks
    if sorted_tasks:
        print(f"\\nTop 5 Priority Tasks:")
        for i, task in enumerate(sorted_tasks[:5], 1):
            print(f"  {i}. {task.task_id} - Priority: {task.priority}, Arrival: {task.arrival_time}min")
    
    # 4. Schedule tasks using divide & conquer
    print(f"\\n{'SCHEDULING PHASE':^70}")
    print("-"*70)
    print("Applying divide & conquer scheduling algorithm...")
    print("Using greedy allocation for task-resource assignment...")
    
    schedule = divide_and_conquer_schedule(sorted_tasks, resources, config)
    
    print(f"✓ Scheduling complete!")
    
    # 5. Display results
    print_schedule_summary(schedule, resources)
    
    # 6. Export schedule
    print(f"{'OUTPUT':^70}")
    print("-"*70)
    try:
        os.makedirs('output', exist_ok=True)
        export_schedule_to_csv(schedule, 'output/schedule.csv')
        print("✓ Schedule exported to: output/schedule.csv")
    except Exception as e:
        print(f"✗ Could not export schedule: {e}")
    
    # 7. Detailed analysis
    scheduled_tasks = schedule['scheduled_tasks']
    deferred_tasks = schedule['deferred_tasks']
    
    if scheduled_tasks:
        print(f"\\n{'DETAILED ANALYSIS':^70}")
        print("-"*70)
        
        # Wait time analysis
        wait_times = [t.get_wait_time() for t in scheduled_tasks]
        if wait_times:
            print(f"Wait Time Statistics:")
            print(f"  Minimum:  {min(wait_times):.0f} minutes")
            print(f"  Maximum:  {max(wait_times):.0f} minutes")
            print(f"  Average:  {sum(wait_times)/len(wait_times):.2f} minutes")
            print(f"  Median:   {sorted(wait_times)[len(wait_times)//2]:.0f} minutes")
        
        # Priority distribution of scheduled vs deferred
        scheduled_priorities = [t.priority for t in scheduled_tasks]
        deferred_priorities = [t.priority for t in deferred_tasks] if deferred_tasks else []
        
        print(f"\\nPriority Distribution:")
        print(f"  Scheduled - Avg Priority: {sum(scheduled_priorities)/len(scheduled_priorities):.2f}")
        if deferred_priorities:
            print(f"  Deferred  - Avg Priority: {sum(deferred_priorities)/len(deferred_priorities):.2f}")
    
    # 8. Recommendations
    if deferred_tasks:
        print(f"\\n{'RECOMMENDATIONS':^70}")
        print("-"*70)
        print(f"⚠ {len(deferred_tasks)} tasks could not be scheduled.")
        print(f"Consider:")
        print(f"  - Extending time horizon beyond {config['time_horizon']} minutes")
        print(f"  - Adding more resources of constrained types")
        print(f"  - Adjusting task priorities or durations")
    
    print("\\n" + "="*70)
    print("Scheduling Complete!")
    print("="*70 + "\\n")


if __name__ == "__main__":
    main()
'''
}


def create_directory_structure():
    """Create all necessary directories"""
    directories = [
        'hospital_scheduler',
        'hospital_scheduler/models',
        'hospital_scheduler/algorithms',
        'hospital_scheduler/utils',
        'hospital_scheduler/data',
        'hospital_scheduler/output'
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"[OK] Created directory: {directory}")


def write_files():
    """Write all files with their content"""
    for filepath, content in FILES.items():
        full_path = os.path.join('hospital_scheduler', filepath)
        
        # Ensure directory exists
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        
        with open(full_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"[OK] Created file: {full_path}")


def create_readme():
    """Create README.md file"""
    readme_content = """# Hospital Resource & Task Scheduling System

## Quick Start

Run the system:
```bash
cd hospital_scheduler
python3 main.py
```

The system will automatically use sample data and generate a schedule!

## Features
- Merge Sort (Divide & Conquer) - O(n log n) sorting
- Divide & Conquer Scheduler - Recursive block scheduling  
- Greedy Allocator - Optimal resource assignment
- Multi-resource task handling
- Comprehensive metrics and reporting

## Output
- Console: Detailed scheduling summary with metrics
- File: `output/schedule.csv` - Complete schedule export

## Configuration
Edit `config.py` to adjust:
- `time_horizon`: Scheduling window (default: 1440 minutes = 24 hours)
- `split_threshold`: Tasks before dividing (default: 20)
- `time_block_size`: Time blocks for D&C (default: 240 minutes = 4 hours)

## Sample Data
The system includes built-in sample data:
- 8 hospital tasks (surgeries, diagnostics, etc.)
- 14 resources (ORs, equipment, staff)

## Requirements
- Python 3.7+
- No external dependencies (pure Python)

## Project Structure
```
hospital_scheduler/
├── main.py                    # Entry point
├── config.py                  # Configuration
├── models/                    # Data models
│   ├── task.py
│   └── resource.py
├── algorithms/                # Core algorithms
│   ├── sorting.py
│   ├── divide_and_conquer.py
│   └── greedy_allocator.py
├── utils/                     # Utilities
│   ├── data_loader.py
│   └── metrics.py
├── data/                      # Input data (optional)
└── output/                    # Generated schedules
```

For detailed documentation, see the full README in the project.
"""
    
    with open('hospital_scheduler/README.md', 'w', encoding='utf-8') as f:
        f.write(readme_content)
    
    print("[OK] Created README.md")


def main():
    """Main setup function"""
    print("\n" + "="*70)
    print("HOSPITAL SCHEDULER - AUTOMATED SETUP")
    print("="*70 + "\n")
    
    print("Setting up project structure...\n")
    
    # Create directories
    create_directory_structure()
    print()
    
    # Write all files
    print("Creating files...")
    write_files()
    print()
    
    # Create README
    create_readme()
    print()
    
    print("="*70)
    print("[SUCCESS] SETUP COMPLETE!")
    print("="*70)
    print("\nTo run the system:")
    print("  1. cd hospital_scheduler")
    print("  2. python main.py")
    print("\nThe system will use built-in sample data and generate results!")
    print("="*70 + "\n")


if __name__ == "__main__":
    main()