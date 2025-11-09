class Task:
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
