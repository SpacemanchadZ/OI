-- CMMS Database Schema with Predictive Maintenance Support

-- Asset/Equipment Table
CREATE TABLE IF NOT EXISTS assets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_code VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    asset_type VARCHAR(100),
    manufacturer VARCHAR(100),
    model VARCHAR(100),
    serial_number VARCHAR(100),
    location VARCHAR(200),
    department VARCHAR(100),
    installation_date DATE,
    purchase_date DATE,
    purchase_cost DECIMAL(12, 2),
    current_value DECIMAL(12, 2),
    warranty_expiry DATE,
    expected_lifetime_years INTEGER,
    criticality VARCHAR(20) CHECK(criticality IN ('Low', 'Medium', 'High', 'Critical')),
    status VARCHAR(50) CHECK(status IN ('Active', 'Inactive', 'Under Maintenance', 'Decommissioned', 'Failed')),
    parent_asset_id INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (parent_asset_id) REFERENCES assets(id) ON DELETE SET NULL
);

-- Work Orders Table
CREATE TABLE IF NOT EXISTS work_orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    work_order_number VARCHAR(50) UNIQUE NOT NULL,
    asset_id INTEGER NOT NULL,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    work_type VARCHAR(50) CHECK(work_type IN ('Preventive', 'Corrective', 'Predictive', 'Emergency', 'Inspection')),
    priority VARCHAR(20) CHECK(priority IN ('Low', 'Medium', 'High', 'Critical')),
    status VARCHAR(50) CHECK(status IN ('Open', 'Assigned', 'In Progress', 'On Hold', 'Completed', 'Cancelled')),
    assigned_to VARCHAR(100),
    requested_by VARCHAR(100),
    scheduled_start TIMESTAMP,
    scheduled_end TIMESTAMP,
    actual_start TIMESTAMP,
    actual_end TIMESTAMP,
    estimated_hours DECIMAL(6, 2),
    actual_hours DECIMAL(6, 2),
    estimated_cost DECIMAL(12, 2),
    actual_cost DECIMAL(12, 2),
    downtime_hours DECIMAL(6, 2),
    completion_notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (asset_id) REFERENCES assets(id) ON DELETE CASCADE
);

-- Maintenance Schedules Table
CREATE TABLE IF NOT EXISTS maintenance_schedules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    schedule_name VARCHAR(200) NOT NULL,
    asset_id INTEGER NOT NULL,
    maintenance_type VARCHAR(50) CHECK(maintenance_type IN ('Time-Based', 'Usage-Based', 'Condition-Based', 'Predictive')),
    frequency_type VARCHAR(50) CHECK(frequency_type IN ('Daily', 'Weekly', 'Monthly', 'Quarterly', 'Yearly', 'Custom')),
    frequency_value INTEGER,
    frequency_unit VARCHAR(20),
    last_performed TIMESTAMP,
    next_due TIMESTAMP,
    estimated_duration DECIMAL(6, 2),
    estimated_cost DECIMAL(12, 2),
    assigned_to VARCHAR(100),
    instructions TEXT,
    checklist TEXT,
    is_active BOOLEAN DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (asset_id) REFERENCES assets(id) ON DELETE CASCADE
);

-- Sensor Data Table (for real-time monitoring and predictive analysis)
CREATE TABLE IF NOT EXISTS sensor_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_id INTEGER NOT NULL,
    sensor_type VARCHAR(100) NOT NULL,
    sensor_location VARCHAR(100),
    measurement_type VARCHAR(100) NOT NULL,
    measurement_value DECIMAL(15, 4),
    measurement_unit VARCHAR(50),
    threshold_min DECIMAL(15, 4),
    threshold_max DECIMAL(15, 4),
    is_anomaly BOOLEAN DEFAULT 0,
    recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (asset_id) REFERENCES assets(id) ON DELETE CASCADE
);

-- Failure History Table
CREATE TABLE IF NOT EXISTS failure_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_id INTEGER NOT NULL,
    work_order_id INTEGER,
    failure_date TIMESTAMP NOT NULL,
    failure_type VARCHAR(100),
    failure_mode VARCHAR(200),
    failure_cause TEXT,
    symptom_description TEXT,
    root_cause_analysis TEXT,
    corrective_action TEXT,
    downtime_hours DECIMAL(6, 2),
    repair_cost DECIMAL(12, 2),
    parts_replaced TEXT,
    preventive_measures TEXT,
    severity VARCHAR(20) CHECK(severity IN ('Minor', 'Moderate', 'Major', 'Critical')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (asset_id) REFERENCES assets(id) ON DELETE CASCADE,
    FOREIGN KEY (work_order_id) REFERENCES work_orders(id) ON DELETE SET NULL
);

-- Spare Parts Inventory Table
CREATE TABLE IF NOT EXISTS spare_parts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    part_number VARCHAR(100) UNIQUE NOT NULL,
    part_name VARCHAR(200) NOT NULL,
    description TEXT,
    manufacturer VARCHAR(100),
    category VARCHAR(100),
    compatible_assets TEXT,
    quantity_in_stock INTEGER DEFAULT 0,
    minimum_stock_level INTEGER DEFAULT 0,
    reorder_point INTEGER DEFAULT 0,
    unit_price DECIMAL(12, 2),
    location VARCHAR(100),
    supplier VARCHAR(200),
    lead_time_days INTEGER,
    last_order_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Parts Usage History Table
CREATE TABLE IF NOT EXISTS parts_usage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    spare_part_id INTEGER NOT NULL,
    work_order_id INTEGER NOT NULL,
    asset_id INTEGER NOT NULL,
    quantity_used INTEGER NOT NULL,
    unit_cost DECIMAL(12, 2),
    total_cost DECIMAL(12, 2),
    used_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (spare_part_id) REFERENCES spare_parts(id) ON DELETE CASCADE,
    FOREIGN KEY (work_order_id) REFERENCES work_orders(id) ON DELETE CASCADE,
    FOREIGN KEY (asset_id) REFERENCES assets(id) ON DELETE CASCADE
);

-- Maintenance Personnel Table
CREATE TABLE IF NOT EXISTS personnel (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_id VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(200) NOT NULL,
    email VARCHAR(200),
    phone VARCHAR(50),
    department VARCHAR(100),
    role VARCHAR(100),
    specialization TEXT,
    hourly_rate DECIMAL(10, 2),
    availability_status VARCHAR(50) CHECK(availability_status IN ('Available', 'Busy', 'On Leave', 'Unavailable')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Predictive Maintenance Predictions Table
CREATE TABLE IF NOT EXISTS predictive_maintenance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_id INTEGER NOT NULL,
    prediction_type VARCHAR(100) NOT NULL,
    prediction_model VARCHAR(100),
    failure_probability DECIMAL(5, 4),
    remaining_useful_life_days INTEGER,
    confidence_score DECIMAL(5, 4),
    recommended_action TEXT,
    prediction_details TEXT,
    factors_contributing TEXT,
    predicted_failure_date TIMESTAMP,
    prediction_made_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_acknowledged BOOLEAN DEFAULT 0,
    acknowledged_by VARCHAR(100),
    acknowledged_at TIMESTAMP,
    work_order_created INTEGER,
    FOREIGN KEY (asset_id) REFERENCES assets(id) ON DELETE CASCADE,
    FOREIGN KEY (work_order_created) REFERENCES work_orders(id) ON DELETE SET NULL
);

-- Asset Metrics Table (for KPIs and analytics)
CREATE TABLE IF NOT EXISTS asset_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_id INTEGER NOT NULL,
    metric_date DATE NOT NULL,
    uptime_hours DECIMAL(6, 2),
    downtime_hours DECIMAL(6, 2),
    availability_percentage DECIMAL(5, 2),
    mtbf DECIMAL(10, 2),  -- Mean Time Between Failures
    mttr DECIMAL(10, 2),  -- Mean Time To Repair
    failure_count INTEGER DEFAULT 0,
    maintenance_count INTEGER DEFAULT 0,
    total_maintenance_cost DECIMAL(12, 2),
    production_output DECIMAL(15, 2),
    efficiency_percentage DECIMAL(5, 2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (asset_id) REFERENCES assets(id) ON DELETE CASCADE,
    UNIQUE(asset_id, metric_date)
);

-- Maintenance Checklists Table
CREATE TABLE IF NOT EXISTS maintenance_checklists (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    work_order_id INTEGER NOT NULL,
    checklist_item VARCHAR(500) NOT NULL,
    is_completed BOOLEAN DEFAULT 0,
    completed_by VARCHAR(100),
    completed_at TIMESTAMP,
    notes TEXT,
    FOREIGN KEY (work_order_id) REFERENCES work_orders(id) ON DELETE CASCADE
);

-- Create Indexes for Performance
CREATE INDEX IF NOT EXISTS idx_assets_status ON assets(status);
CREATE INDEX IF NOT EXISTS idx_assets_type ON assets(asset_type);
CREATE INDEX IF NOT EXISTS idx_work_orders_status ON work_orders(status);
CREATE INDEX IF NOT EXISTS idx_work_orders_asset ON work_orders(asset_id);
CREATE INDEX IF NOT EXISTS idx_work_orders_priority ON work_orders(priority);
CREATE INDEX IF NOT EXISTS idx_sensor_data_asset ON sensor_data(asset_id);
CREATE INDEX IF NOT EXISTS idx_sensor_data_recorded ON sensor_data(recorded_at);
CREATE INDEX IF NOT EXISTS idx_sensor_data_anomaly ON sensor_data(is_anomaly);
CREATE INDEX IF NOT EXISTS idx_maintenance_schedules_asset ON maintenance_schedules(asset_id);
CREATE INDEX IF NOT EXISTS idx_maintenance_schedules_next_due ON maintenance_schedules(next_due);
CREATE INDEX IF NOT EXISTS idx_failure_history_asset ON failure_history(asset_id);
CREATE INDEX IF NOT EXISTS idx_predictive_maintenance_asset ON predictive_maintenance(asset_id);
CREATE INDEX IF NOT EXISTS idx_predictive_maintenance_probability ON predictive_maintenance(failure_probability);
