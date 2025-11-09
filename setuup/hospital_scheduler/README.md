# Hospital Resource & Task Scheduling System

## Quick Start

Run the system:
```bash
cd hospital_scheduler
python -m streamlit run app.py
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
