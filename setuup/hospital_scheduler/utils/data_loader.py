import csv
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
