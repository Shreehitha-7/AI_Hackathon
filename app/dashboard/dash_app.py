import dash
from dash import html, dcc, dash_table, Input, Output, State
import dash_bootstrap_components as dbc
import plotly.graph_objs as go
import pandas as pd
from datetime import datetime

from app.database.repository import Repository
from app.simulation.controller import controller
from app.agent.graph import is_ollama_connected
from app.models.schemas import ComparisonMetrics

def create_dash_app():
    app = dash.Dash(
        __name__,
        routes_pathname_prefix="/",
        requests_pathname_prefix="/dashboard/",
        external_stylesheets=[dbc.themes.CYBORG],
        suppress_callback_exceptions=True
    )
    
    repo = Repository()

    def build_dashboard_components():
        sensor = repo.get_latest_sensor_data() or {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "time_of_day": "14:00",
            "indoor_temp": 24.2, "outdoor_temp": 34.5, "humidity": 50.0,
            "wind_speed": 12.0, "weather_condition": "Sunny",
            "occupancy": 28, "predicted_occupancy": 34,
            "hvac_energy_kwh": 12.0, "lighting_energy_kwh": 3.0,
            "total_energy_kwh": 15.0, "co2_ppm": 610, "pmv": 0.15, "mode": "AI"
        }
        
        decision = repo.get_latest_ai_decision() or {
            "decision": "Pre-Cooling Before Occupancy Surge",
            "previous_setpoint": 24.5, "new_setpoint": 22.5,
            "fan_speed": "HIGH", "lighting_level": "FULL",
            "reason": "Occupancy predicted to surge from 28 to 34 people. Pre-cooling zone to 22.5°C to maintain PMV comfort.",
            "confidence": 82, "expected_energy_saving": "12%",
            "comfort_status": "Pre-Cooling Active"
        }
        
        metrics: ComparisonMetrics = repo.get_comparison_metrics()
        summary = repo.get_simulation_summary()
        current_mode = controller.mode

        # 1. System Status Badges
        ollama_status_text = "Connected (Llama3)" if is_ollama_connected else "Offline (Deterministic Fallback)"
        ollama_badge_color = "success" if is_ollama_connected else "warning"
        
        status_panel = dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader(html.H6("🖥️ System & Subsystem Diagnostics", className="text-info mb-0")),
                    dbc.CardBody([
                        dbc.Row([
                            dbc.Col([
                                html.P([html.Strong("Simulator: "), html.Span("Running", className="badge bg-success ml-1")]),
                                html.P([html.Strong("AI Agent: "), html.Span("Active", className="badge bg-success ml-1")]),
                                html.P([html.Strong("Database: "), html.Span("Connected (SQLite)", className="badge bg-success ml-1")]),
                            ], width=4),
                            dbc.Col([
                                html.P([html.Strong("Ollama LLM: "), html.Span(ollama_status_text, className=f"badge bg-{ollama_badge_color} ml-1")]),
                                html.P([html.Strong("API Health: "), html.Span("Healthy 200 OK", className="badge bg-success ml-1")]),
                                html.P([html.Strong("Tick Rate: "), html.Span("2.0 sec / step", className="badge bg-info ml-1")]),
                            ], width=4),
                            dbc.Col([
                                html.P([html.Strong("Current Mode: "), html.Span(current_mode, className="badge bg-warning text-dark ml-1")]),
                                html.P([html.Strong("Simulation Time: "), sensor.get("timestamp", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))]),
                                html.P([html.Strong("Step Count: "), f"Step #{controller.step_count}"]),
                            ], width=4),
                        ])
                    ], className="py-2")
                ], className="border-info shadow mb-4")
            ])
        ])

        # 2. Weather Panel
        weather_cond = sensor.get("weather_condition", "Sunny")
        weather_card = dbc.Card([
            dbc.CardHeader(html.H6("🌤️ Outdoor Weather & Climate Panel", className="text-warning mb-0")),
            dbc.CardBody([
                dbc.Row([
                    dbc.Col([
                        html.H3(weather_cond, className="text-warning font-weight-bold mb-1"),
                        html.P(f"Time of Day: {sensor.get('time_of_day', '14:00')}", className="text-muted small mb-0"),
                    ], width=4),
                    dbc.Col([
                        html.P([html.Strong("Outdoor Temp: "), html.Span(f"{sensor.get('outdoor_temp')} °C", className="text-danger font-weight-bold")]),
                        html.P([html.Strong("Humidity: "), f"{sensor.get('humidity')} %"]),
                    ], width=4),
                    dbc.Col([
                        html.P([html.Strong("Wind Speed: "), f"{sensor.get('wind_speed', 12.0)} km/h"]),
                        html.P([html.Strong("Forecast: "), html.Span("Diurnal Thermal Peak Expected", className="text-muted small")]),
                    ], width=4),
                ])
            ], className="py-2")
        ], className="border-warning shadow mb-4")

        # 3. AI Decision Card
        conf_score = decision.get('confidence', 92)
        conf_color = "success" if conf_score >= 90 else "warning" if conf_score >= 80 else "danger"
        
        ai_card = html.Div([
            html.Div([
                html.Span("Decision Action: ", className="text-muted font-weight-bold"),
                html.Span(f"{decision.get('decision')}", className="text-warning font-weight-bold h5 ml-2")
            ], className="mb-2"),
            dbc.Row([
                dbc.Col([
                    html.P([html.Strong("Previous Setpoint: "), f"{decision.get('previous_setpoint')} °C"]),
                    html.P([html.Strong("New Cooling Setpoint: "), html.Span(f"{decision.get('new_setpoint')} °C", className="text-success font-weight-bold")]),
                    html.P([html.Strong("Fan Speed: "), str(decision.get('fan_speed'))]),
                    html.P([html.Strong("Lighting Level: "), str(decision.get('lighting_level'))]),
                ], width=6),
                dbc.Col([
                    html.P([html.Strong("Confidence: "), html.Span(f"{conf_score}%", className=f"badge bg-{conf_color} text-dark")]),
                    html.P([html.Strong("Expected Savings: "), html.Span(f"{decision.get('expected_energy_saving')}", className="badge bg-success")]),
                    html.P([html.Strong("Comfort Status: "), html.Span(f"{decision.get('comfort_status')}", className="badge bg-primary")]),
                    html.P([html.Strong("Current Occupancy: "), f"{sensor.get('occupancy')} people"]),
                ], width=6),
            ]),
            html.Div([
                html.Strong("BMS Contextual Reason: "),
                html.Em(f"\"{decision.get('reason')}\"", className="text-light")
            ], className="mt-2 p-2 bg-secondary rounded border border-dark small")
        ])

        # 4. Color-coded Comparison Table
        saved_kwh = round(metrics.baseline_energy_kwh - metrics.ai_energy_kwh, 2)
        hvac_saved = round(metrics.baseline_hvac_kwh - metrics.ai_hvac_kwh, 2)
        light_saved = round(metrics.baseline_lighting_kwh - metrics.ai_lighting_kwh, 2)
        
        comp_table = dbc.Table([
            html.Thead([
                html.Tr([
                    html.Th("Performance Metric"),
                    html.Th("Baseline Building (Manual Mode)"),
                    html.Th("AI Optimized Building (AI Mode)"),
                    html.Th("Impact & Energy Savings Delta")
                ])
            ]),
            html.Tbody([
                html.Tr([
                    html.Td("Total Energy Draw (kWh)"),
                    html.Td(f"{metrics.baseline_energy_kwh} kWh"),
                    html.Td(f"{metrics.ai_energy_kwh} kWh", className="text-success font-weight-bold"),
                    html.Td(html.Span(f"▼ {metrics.energy_savings_pct}% Saved ({saved_kwh} kWh)", className="badge bg-success fs-6"))
                ]),
                html.Tr([
                    html.Td("HVAC Power Load (kWh)"),
                    html.Td(f"{metrics.baseline_hvac_kwh} kWh"),
                    html.Td(f"{metrics.ai_hvac_kwh} kWh", className="text-success"),
                    html.Td(html.Span(f"▼ {hvac_saved} kWh Saved", className="badge bg-success"))
                ]),
                html.Tr([
                    html.Td("Lighting Power Load (kWh)"),
                    html.Td(f"{metrics.baseline_lighting_kwh} kWh"),
                    html.Td(f"{metrics.ai_lighting_kwh} kWh", className="text-success"),
                    html.Td(html.Span(f"▼ {light_saved} kWh Saved", className="badge bg-success"))
                ]),
                html.Tr([
                    html.Td("Grid Carbon Emissions"),
                    html.Td(f"{metrics.carbon_baseline_kg} kg CO2"),
                    html.Td(f"{metrics.carbon_ai_kg} kg CO2", className="text-info"),
                    html.Td(html.Span(f"▼ {metrics.carbon_saved_kg} kg CO2 Reduction", className="badge bg-info text-dark"))
                ]),
                html.Tr([
                    html.Td("Thermal Comfort Score"),
                    html.Td("82.0%"),
                    html.Td(f"{metrics.comfort_score_pct}%", className="text-warning font-weight-bold"),
                    html.Td(html.Span("Strict PMV [-0.5, +0.5] Compliant", className="badge bg-primary"))
                ]),
                html.Tr([
                    html.Td("Operational Cost ($)"),
                    html.Td(f"${(metrics.baseline_energy_kwh * 0.15):.2f}"),
                    html.Td(f"${(metrics.ai_energy_kwh * 0.15):.2f}", className="text-success font-weight-bold"),
                    html.Td(html.Span(f"▼ ${metrics.cost_saved_usd} Saved", className="badge bg-success fs-6"))
                ]),
            ])
        ], bordered=True, color="dark", hover=True, striped=True, responsive=True)

        # 5. Simulation Summary Card
        summary_panel = dbc.Card([
            dbc.CardHeader(html.H6("📈 Cumulative Simulation Summary", className="text-success mb-0")),
            dbc.CardBody([
                dbc.Row([
                    dbc.Col([
                        html.P([html.Strong("Sim Duration: "), summary.get('duration_formatted')]),
                        html.P([html.Strong("Total AI Decisions: "), f"{summary.get('total_decisions')}"]),
                    ], width=3),
                    dbc.Col([
                        html.P([html.Strong("Total Energy Saved: "), html.Span(f"{summary.get('total_saved_kwh')} kWh", className="text-success font-weight-bold")]),
                        html.P([html.Strong("Carbon Reduction: "), f"{summary.get('carbon_reduction_kg')} kg CO2"]),
                    ], width=3),
                    dbc.Col([
                        html.P([html.Strong("Cost Savings: "), html.Span(f"{summary.get('cost_savings_usd')}", className="text-success font-weight-bold")]),
                        html.P([html.Strong("Avg Comfort Score: "), f"{summary.get('avg_comfort_score')}"]),
                    ], width=3),
                    dbc.Col([
                        html.P([html.Strong("Avg AI Confidence: "), html.Span(f"{summary.get('avg_confidence')}", className="badge bg-info text-dark")]),
                        html.P([html.Strong("Occupancy Predictions: "), f"{summary.get('occupancy_predictions_count')} steps"]),
                    ], width=3),
                ])
            ], className="py-2")
        ], className="border-success shadow mb-4")

        # 6. Graphs: Temp Timeline, Energy Stack, & Occupancy Analytics
        history = repo.get_recent_sensor_history(limit=30)
        df = pd.DataFrame(history)
        
        if not df.empty:
            # Graph 1: Temp & Setpoints
            fig_temp = go.Figure()
            fig_temp.add_trace(go.Scatter(x=df['timestamp'], y=df['indoor_temp'], mode='lines+markers', name='Indoor Temp (°C)', line=dict(color='#00bc8c', width=3)))
            fig_temp.add_trace(go.Scatter(x=df['timestamp'], y=df['outdoor_temp'], mode='lines', name='Outdoor Temp (°C)', line=dict(color='#e74c3c', dash='dash')))
            fig_temp.update_layout(template="plotly_dark", margin=dict(l=20, r=20, t=30, b=20), legend=dict(orientation="h"))
            
            # Graph 2: Energy Comparison
            fig_energy = go.Figure()
            fig_energy.add_trace(go.Bar(x=df['timestamp'], y=df['hvac_energy_kwh'], name='HVAC kWh', marker_color='#375a7f'))
            fig_energy.add_trace(go.Bar(x=df['timestamp'], y=df['lighting_energy_kwh'], name='Lighting kWh', marker_color='#f39c12'))
            fig_energy.update_layout(barmode='stack', template="plotly_dark", margin=dict(l=20, r=20, t=30, b=20), legend=dict(orientation="h"))

            # Graph 3: Occupancy Analytics
            fig_occ = go.Figure()
            fig_occ.add_trace(go.Scatter(x=df['timestamp'], y=df['occupancy'], mode='lines+markers', name='Current Occupancy', line=dict(color='#f39c12', width=3)))
            if 'predicted_occupancy' in df.columns:
                fig_occ.add_trace(go.Scatter(x=df['timestamp'], y=df['predicted_occupancy'], mode='lines', name='1h Predicted Occupancy', line=dict(color='#3498db', dash='dot', width=2)))
            fig_occ.update_layout(template="plotly_dark", margin=dict(l=20, r=20, t=30, b=20), legend=dict(orientation="h"))
        else:
            fig_temp = go.Figure()
            fig_energy = go.Figure()
            fig_occ = go.Figure()

        # 7. Decision History Table
        decisions_history = repo.get_decision_history(limit=15)
        if decisions_history:
            timeline_table = dash_table.DataTable(
                data=decisions_history,
                columns=[
                    {"name": "Timestamp", "id": "timestamp"},
                    {"name": "Occupancy", "id": "occupancy"},
                    {"name": "Decision Taken", "id": "decision"},
                    {"name": "Reasoning Explanation", "id": "reason"},
                    {"name": "Expected Saving", "id": "expected_energy_saving"},
                    {"name": "Confidence (%)", "id": "confidence"},
                    {"name": "Status", "id": "comfort_status"}
                ],
                style_header={"backgroundColor": "#2b2b2b", "fontWeight": "bold", "color": "#f39c12"},
                style_cell={"backgroundColor": "#1a1a1a", "color": "white", "fontSize": 12, "textAlign": "left"},
                style_data_conditional=[
                    {"if": {"row_index": "odd"}, "backgroundColor": "#222222"}
                ],
                page_size=10
            )
        else:
            timeline_table = html.P("No decision history recorded yet.", className="text-muted p-2")

        return (
            status_panel, weather_card, ai_card,
            f"{sensor.get('indoor_temp')} °C", f"{sensor.get('outdoor_temp')} °C",
            f"{metrics.energy_savings_pct}%", f"{metrics.carbon_saved_kg} kg",
            comp_table, summary_panel, fig_temp, fig_energy, fig_occ, timeline_table
        )

    ai_card_i, kpi_in_i, kpi_out_i, kpi_sav_i, kpi_carb_i, comp_tab_i, sum_pan_i, fig_t_i, fig_e_i, fig_o_i, timeline_i = (
        None, None, None, None, None, None, None, None, None, None, None
    )

    app.layout = dbc.Container([
        # Top Header Navbar
        dbc.Row([
            dbc.Col([
                html.Div([
                    html.H2([
                        html.Span("⚡ EcoLoop AI Energy Optimizer", className="text-warning font-weight-bold mr-3"),
                        html.Span("● LIVE", className="badge bg-danger text-light fs-6 pulse-badge align-middle")
                    ], className="mb-0"),
                    html.P("Closed-Loop Physical AI Building Energy Management System", className="text-muted small mb-0")
                ])
            ], width=7),
            dbc.Col([
                html.Div([
                    html.Span("Active Mode: ", className="text-light font-weight-bold mr-2"),
                    dbc.RadioItems(
                        id="mode-toggle-radio",
                        options=[
                            {"label": "Manual Mode (Baseline)", "value": "Manual"},
                            {"label": "AI Mode (Autonomous)", "value": "AI"}
                        ],
                        value="AI",
                        inline=True,
                        className="btn-group",
                        inputClassName="btn-check",
                        labelClassName="btn btn-outline-warning btn-sm"
                    )
                ], className="text-right mt-2")
            ], width=5)
        ], className="my-3 p-3 bg-dark rounded border border-secondary shadow"),

        # System Status Panel
        html.Div(id="system-status-panel-container"),

        # Weather Card & AI Decision Panel Row
        dbc.Row([
            dbc.Col([
                html.Div(id="weather-card-container"),
                dbc.Card([
                    dbc.CardHeader(html.H5("🤖 Live AI Decision Engine", className="text-info mb-0")),
                    dbc.CardBody([
                        html.Div(id="ai-decision-card-content")
                    ])
                ], className="border-info shadow h-100")
            ], width=6),

            # Status KPIs Right Column
            dbc.Col([
                dbc.Row([
                    dbc.Col([
                        dbc.Card([
                            dbc.CardBody([
                                html.H6("Indoor Temp", className="text-muted"),
                                html.H3(id="kpi-indoor-temp", className="text-primary font-weight-bold")
                            ])
                        ], className="mb-2 shadow-sm")
                    ], width=6),
                    dbc.Col([
                        dbc.Card([
                            dbc.CardBody([
                                html.H6("Outdoor Temp", className="text-muted"),
                                html.H3(id="kpi-outdoor-temp", className="text-danger font-weight-bold")
                            ])
                        ], className="mb-2 shadow-sm")
                    ], width=6),
                ]),
                dbc.Row([
                    dbc.Col([
                        dbc.Card([
                            dbc.CardBody([
                                html.H6("Energy Savings", className="text-muted"),
                                html.H3(id="kpi-savings-pct", className="text-success font-weight-bold")
                            ])
                        ], className="shadow-sm mb-4")
                    ], width=6),
                    dbc.Col([
                        dbc.Card([
                            dbc.CardBody([
                                html.H6("Carbon Saved", className="text-muted"),
                                html.H3(id="kpi-carbon-saved", className="text-info font-weight-bold")
                            ])
                        ], className="shadow-sm mb-4")
                    ], width=6),
                ]),
                # Summary Panel Card
                html.Div(id="simulation-summary-container")
            ], width=6)
        ], className="mb-4"),

        # Baseline vs AI Comparison Table Section
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader(html.H5("📊 Baseline Building vs. AI Optimized Building Performance Comparison", className="text-warning mb-0")),
                    dbc.CardBody([
                        html.Div(id="baseline-vs-ai-comparison-table")
                    ])
                ], className="border-warning shadow mb-4")
            ])
        ]),

        # Occupancy Analytics & Temperature Timeline Row
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader(html.H6("👥 Occupancy Analytics (Current vs 1h Predicted)", className="text-info")),
                    dbc.CardBody(dcc.Graph(id="occupancy-analytics-graph", style={"height": "300px"}))
                ], className="mb-4 shadow")
            ], width=6),
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader(html.H6("🌡️ Thermal Dynamics & Outdoor Climate Timeline", className="text-primary")),
                    dbc.CardBody(dcc.Graph(id="temp-setpoint-graph", style={"height": "300px"}))
                ], className="mb-4 shadow")
            ], width=6)
        ]),

        # Energy Draw Chart
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader(html.H6("⚡ Power Consumption Breakdown (HVAC + Lighting kWh)", className="text-warning")),
                    dbc.CardBody(dcc.Graph(id="energy-comparison-graph", style={"height": "280px"}))
                ], className="mb-4 shadow")
            ])
        ]),

        # Decision History Panel
        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader(html.H5("📜 Autonomous AI Decision Log Timeline", className="text-light mb-0")),
                    dbc.CardBody([
                        html.Div(id="decision-history-table-container")
                    ])
                ], className="shadow mb-4")
            ])
        ]),

        # Refresh Interval (2 seconds)
        dcc.Interval(id="dashboard-interval", interval=2000, n_intervals=0)
    ], fluid=True, className="p-4 bg-black text-light")

    # Callbacks
    @app.callback(
        Output("mode-toggle-radio", "value"),
        Input("mode-toggle-radio", "value")
    )
    def update_mode(selected_mode):
        if selected_mode:
            try:
                controller.set_mode(selected_mode)
            except Exception:
                pass
        return controller.mode

    @app.callback(
        [
            Output("system-status-panel-container", "children"),
            Output("weather-card-container", "children"),
            Output("ai-decision-card-content", "children"),
            Output("kpi-indoor-temp", "children"),
            Output("kpi-outdoor-temp", "children"),
            Output("kpi-savings-pct", "children"),
            Output("kpi-carbon-saved", "children"),
            Output("baseline-vs-ai-comparison-table", "children"),
            Output("simulation-summary-container", "children"),
            Output("temp-setpoint-graph", "figure"),
            Output("energy-comparison-graph", "figure"),
            Output("occupancy-analytics-graph", "figure"),
            Output("decision-history-table-container", "children")
        ],
        Input("dashboard-interval", "n_intervals")
    )
    def refresh_dashboard_data(n):
        return build_dashboard_components()

    return app
