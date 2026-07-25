# EcoLoop Building Agents Architecture & System Diagrams

## 1. High-Level System Architecture Diagram

```mermaid
graph TB
    subgraph Physical Building & Simulation Layer
        EP[EnergyPlus Engine / PyEnergyPlus]
        SBS[Smart Building Simulator Fallback]
    end

    subgraph Data & Perception Layer
        SC[Sensor Collector Module]
        DB[(SQLite Database: sensor_data, ai_decisions, simulation_logs)]
    end

    subgraph FastMCP Tools & Context Layer
        MCP[MCP Server Tools]
        W[get_weather]
        O[predict_occupancy]
        C[estimate_carbon]
        S[update_setpoints]
        MCP --- W
        MCP --- O
        MCP --- C
        MCP --- S
    end

    subgraph LangGraph Physical AI Agent Layer
        IN[Node 1: Input Node]
        TC[Node 2: Tool Calling Node]
        RN[Node 3: Reasoning Node - Ollama / Llama3]
        ON[Node 4: Output Node & Safety Validation]
        
        IN --> TC
        TC --> RN
        RN --> ON
    end

    subgraph Control & Visualization Layer
        API[FastAPI REST Server]
        DASH[Plotly Dash BMS Control Center]
        REP[Automated Report Generator]
    end

    EP & SBS --> SC
    SC --> DB
    SC --> API
    API --> IN
    ON --> S
    S --> EP & SBS
    DB --> DASH
    DB --> REP
```

---

## 2. Closed-Loop Control Flow Diagram

```mermaid
flowchart TD
    Start([Start Simulation Step]) --> ReadSensors[Read EnergyPlus / Simulator Sensors]
    ReadSensors --> Collect[Sensor Collector Formats Metrics & Computes PMV]
    Collect --> ModeCheck{Operating Mode?}
    
    ModeCheck -- Manual Mode --> FixedControl[Apply Baseline Setpoint 22°C & High Fan]
    ModeCheck -- AI Mode --> TriggerAgent[Trigger 4-Node LangGraph Agent]
    
    TriggerAgent --> MCPContext[Query MCP Weather & Occupancy Forecasts]
    MCPContext --> Reasoning[LLM / Llama3 Reasoning Engine]
    Reasoning --> Validate[Safety Guardrails & Deadband Validation]
    
    Validate --> InjectControl[Actuate HVAC & Lighting Setpoints]
    FixedControl --> StoreDB[Store Metrics in SQLite Database]
    InjectControl --> StoreDB
    
    StoreDB --> UpdateDash[Refresh Real-time Dash BMS Dashboard]
    UpdateDash --> NextStep[Wait Step Interval & Repeat]
```

---

## 3. System Sequence Diagram

```mermaid
sequenceDiagram
    autonumber
    actor Judge as User / BMS Operator
    participant Controller as Simulation Controller
    participant Sim as Smart Simulator / PyEnergyPlus
    participant Collector as Sensor Collector
    participant DB as SQLite Store
    participant Agent as LangGraph Agent (Llama3)
    participant MCP as MCP Tools Server
    participant Dash as Plotly Dash UI

    Judge->>Controller: POST /start or Toggle AI Mode
    loop Every Simulation Timestep (2.0s)
        Controller->>Sim: step(mode)
        Sim-->>Controller: Raw Environment State
        Controller->>Collector: collect(raw_state)
        Collector-->>Controller: SensorData (Temp, Humidity, PMV, CO2, kWh)
        Controller->>DB: insert_sensor_data()
        
        alt AI Mode Active
            Controller->>Agent: invoke(sensor_data)
            Agent->>MCP: get_weather() & predict_occupancy()
            MCP-->>Agent: Weather Trend & Occupancy Surge Forecast
            Agent->>Agent: Reason & Validate Safety Boundaries
            Agent-->>Controller: AIDecision JSON
            Controller->>DB: insert_ai_decision()
            Controller->>Sim: set_controls(new_setpoint, fan, lighting)
        end
        
        Dash->>DB: Refresh Query
        DB-->>Dash: Sensor History & Decision Log
        Dash-->>Judge: Render AI Decision Panel & Timeline
    end
```
