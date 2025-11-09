class Resource:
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
