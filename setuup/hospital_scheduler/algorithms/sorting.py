def merge_sort(tasks, key_func=None):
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
