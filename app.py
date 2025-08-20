import streamlit as st
import pandas as pd
import io
import plotly.express as px
from datetime import datetime
import uuid

# AWS Pricing Rates (based on provided data and additional services)
AWS_PRICING_RATES = {
    "Relational Database Service": {"rate": 1018.50, "unit": "fixed"},
    "Simple Storage Service": {"rate": 0.023, "unit": "per GB-Mo"},
    "OpenSearch Service": {
        "t3.medium.search instance hour": {"rate": 0.084, "unit": "per hour"},
        "gp3 storage": {"rate": 0.1452, "unit": "per GB-Mo"}
    },
    "Elastic Compute Cloud": {
        "NAT Gateway Data Processed": {"rate": 0.052, "unit": "per GB"},
        "NAT Gateway Hour": {"rate": 0.052, "unit": "per hour"},
        "t3a.micro Instance Hour": {"rate": 0.0108, "unit": "per hour"},
        "t2.medium Instance Hour": {"rate": 0.0536, "unit": "per hour"},
        "gp3 storage": {"rate": 0.0952, "unit": "per GB-Mo"},
        "gp2 storage": {"rate": 0.119, "unit": "per GB-Mo"},
        "snapshot storage": {"rate": 0.05, "unit": "per GB-Mo"},
        "gp3 MiBps-month": {"rate": 0.0476, "unit": "per MiBps-month"}
    },
    "Lambda": {
        "Compute GB-Second": {"rate": 0.00001667, "unit": "per GB-Second"},
        "Requests": {"rate": 0.0000002, "unit": "per request"},
        "Ephemeral Storage": {"rate": 0.000000037, "unit": "per GB-Second"}
    },
    "CloudWatch": {
        "Log Data Ingested": {"rate": 0.63, "unit": "per GB"},
        "Log Storage": {"rate": 0.0324, "unit": "per GB-Mo"},
        "Log Data Delivered to S3": {"rate": 0.285, "unit": "per GB"},
        "Alarm Metric (Standard)": {"rate": 0.10, "unit": "per alarm metric month"},
        "Alarm Metric (High Resolution)": {"rate": 0.30, "unit": "per alarm metric month"}
    },
    "Secrets Manager": {
        "Secrets": {"rate": 0.40, "unit": "per secret"},
        "API Requests": {"rate": 0.000005, "unit": "per request"}
    },
    "GuardDuty": {
        "Events Analyzed": {"rate": 0.0000046, "unit": "per event"},
        "S3 Data Events Analyzed": {"rate": 0.00000104, "unit": "per event"},
        "Events Analyzed Bytes": {"rate": 0.00112, "unit": "per GB"}
    },
    "API Gateway": {
        "REST API Requests": {"rate": 0.0000037, "unit": "per request"},
        "WebSocket Connection Minutes": {"rate": 0.000000285, "unit": "per connection minute"},
        "WebSocket Messages": {"rate": 0.00000114, "unit": "per message"}
    },
    "Virtual Private Cloud": {
        "Public IPv4 Address (Idle)": {"rate": 0.005, "unit": "per hour"},
        "Public IPv4 Address (In-use)": {"rate": 0.005, "unit": "per hour"},
        "VPC Endpoint Data Processed": {"rate": 0.01, "unit": "per GB"},
        "VPC Endpoint Hour": {"rate": 0.012, "unit": "per hour"}
    },
    "Data Transfer": {
        "Regional Data Transfer": {"rate": 0.01, "unit": "per GB"},
        "Data Transfer Out": {"rate": 0.09, "unit": "per GB"}
    },
    "WAF": {
        "Bot Control": {"rate": 10.00, "unit": "per month"},
        "RuleV2": {"rate": 1.00, "unit": "per rule per month"},
        "WebACLV2": {"rate": 5.00, "unit": "per ACL per month"},
        "Requests": {"rate": 0.0000006, "unit": "per request"}
    },
    "Simple Email Service": {
        "Emails Received": {"rate": 0.0001, "unit": "per email"},
        "Email Chunks Received": {"rate": 0.00009, "unit": "per chunk"},
        "Emails Sent": {"rate": 0.0001, "unit": "per recipient"},
        "Attachment Data": {"rate": 0.12, "unit": "per GB"},
        "Dedicated IPs": {"rate": 0.00008, "unit": "per IP"},
        "Subscription": {"rate": 15.00, "unit": "per month"}
    },
    "Step Functions": {
        "State Transitions": {"rate": 0.000025, "unit": "per state transition"}
    },
    "CodeBuild": {
        "Build Minutes (g1.medium)": {"rate": 0.01, "unit": "per minute"},
        "Build Minutes (g1.small)": {"rate": 0.005, "unit": "per minute"}
    },
    "Security Hub": {
        "Compliance Checks": {"rate": 0.001, "unit": "per check"}
    },
    "Translate": {
        "Text Translation": {"rate": 0.000015, "unit": "per character"}
    },
    "Key Management Service": {
        "KMS Keys": {"rate": 1.00, "unit": "per key per month"},
        "KMS Requests": {"rate": 0.000003, "unit": "per request"}
    },
    "Config": {
        "Configuration Items Recorded": {"rate": 0.003, "unit": "per item"}
    },
    "CodePipeline": {
        "Action Execution Minutes": {"rate": 0.002, "unit": "per minute"},
        "Active Pipelines": {"rate": 1.00, "unit": "per pipeline per month"}
    },
    "Amplify": {
        "Build Duration": {"rate": 0.01, "unit": "per minute"},
        "Hosting Compute Requests": {"rate": 0.00000025, "unit": "per request"},
        "Hosting Compute Duration": {"rate": 0.000000055, "unit": "per GB-Second"},
        "Bandwidth": {"rate": 0.14, "unit": "per GB"}
    },
    "CloudFront": {
        "Data Transfer Out": {"rate": 0.085, "unit": "per GB"}
    },
    "DynamoDB": {
        "Write Request Units": {"rate": 0.00000125, "unit": "per write unit"},
        "Read Request Units": {"rate": 0.00000025, "unit": "per read unit"},
        "Storage": {"rate": 0.25, "unit": "per GB-Mo"}
    },
    "SQS": {
        "Standard Queue Requests": {"rate": 0.0000004, "unit": "per request"}
    },
    "SNS": {
        "Notifications": {"rate": 0.0000005, "unit": "per notification"}
    }
}

# Prefilled data based on provided AWS pricing data
PREFILLED_DATA = [
    {"Description": "Relational Database Service", "Sub-Service": "", "Usage Quantity": "", "Usage Unit": "fixed", "Amount in USD": 1018.50},
    {"Description": "Simple Storage Service", "Sub-Service": "", "Usage Quantity": "", "Usage Unit": "per GB-Mo", "Amount in USD": 329.34},
    {"Description": "OpenSearch Service", "Sub-Service": "t3.medium.search instance hour", "Usage Quantity": "3720", "Usage Unit": "per hour", "Amount in USD": 312.48},
    {"Description": "OpenSearch Service", "Sub-Service": "gp3 storage", "Usage Quantity": "100", "Usage Unit": "per GB-Mo", "Amount in USD": 14.52},
    {"Description": "Elastic Compute Cloud", "Sub-Service": "snapshot storage", "Usage Quantity": "35.894", "Usage Unit": "per GB-Mo", "Amount in USD": 1.79},
    {"Description": "Elastic Compute Cloud", "Sub-Service": "NAT Gateway Data Processed", "Usage Quantity": "2251.214", "Usage Unit": "per GB", "Amount in USD": 117.06},
    {"Description": "Elastic Compute Cloud", "Sub-Service": "NAT Gateway Hour", "Usage Quantity": "744", "Usage Unit": "per hour", "Amount in USD": 38.69},
    {"Description": "Elastic Compute Cloud", "Sub-Service": "t3a.micro Instance Hour", "Usage Quantity": "443.816", "Usage Unit": "per hour", "Amount in USD": 4.79},
    {"Description": "Elastic Compute Cloud", "Sub-Service": "t2.medium Instance Hour", "Usage Quantity": "744", "Usage Unit": "per hour", "Amount in USD": 39.88},
    {"Description": "Elastic Compute Cloud", "Sub-Service": "gp3 MiBps-month", "Usage Quantity": "0.024", "Usage Unit": "per MiBps-month", "Amount in USD": 1.19},
    {"Description": "Elastic Compute Cloud", "Sub-Service": "snapshot storage", "Usage Quantity": "92.492", "Usage Unit": "per GB-Mo", "Amount in USD": 4.99},
    {"Description": "Elastic Compute Cloud", "Sub-Service": "gp3 storage", "Usage Quantity": "364", "Usage Unit": "per GB-Mo", "Amount in USD": 34.65},
    {"Description": "Elastic Compute Cloud", "Sub-Service": "gp2 storage", "Usage Quantity": "12", "Usage Unit": "per GB-Mo", "Amount in USD": 1.43},
    {"Description": "Elastic Compute Cloud", "Sub-Service": "snapshot storage", "Usage Quantity": "66.027", "Usage Unit": "per GB-Mo", "Amount in USD": 3.30},
    {"Description": "Lambda", "Sub-Service": "Compute GB-Second", "Usage Quantity": "10331834.849", "Usage Unit": "per GB-Second", "Amount in USD": 172.20},
    {"Description": "Lambda", "Sub-Service": "Ephemeral Storage", "Usage Quantity": "16307122.573", "Usage Unit": "per GB-Second", "Amount in USD": 0.60},
    {"Description": "Lambda", "Sub-Service": "Requests", "Usage Quantity": "24762022", "Usage Unit": "per request", "Amount in USD": 4.95},
    {"Description": "Lambda", "Sub-Service": "Compute GB-Second", "Usage Quantity": "130875.764", "Usage Unit": "per GB-Second", "Amount in USD": 2.18},
    {"Description": "Lambda", "Sub-Service": "Requests", "Usage Quantity": "96029", "Usage Unit": "per request", "Amount in USD": 0.02},
    {"Description": "CloudWatch", "Sub-Service": "Alarm Metric (Standard)", "Usage Quantity": "59.032", "Usage Unit": "per alarm metric month", "Amount in USD": 5.90},
    {"Description": "CloudWatch", "Sub-Service": "Alarm Metric (High Resolution)", "Usage Quantity": "4", "Usage Unit": "per alarm metric month", "Amount in USD": 1.20},
    {"Description": "CloudWatch", "Sub-Service": "Log Data Delivered to S3", "Usage Quantity": "122.431", "Usage Unit": "per GB", "Amount in USD": 34.89},
    {"Description": "CloudWatch", "Sub-Service": "Log Storage", "Usage Quantity": "44.024", "Usage Unit": "per GB-Mo", "Amount in USD": 1.43},
    {"Description": "CloudWatch", "Sub-Service": "Log Data Ingested", "Usage Quantity": "74.36", "Usage Unit": "per GB", "Amount in USD": 46.85},
    {"Description": "CloudWatch", "Sub-Service": "Log Data Ingested", "Usage Quantity": "31.217", "Usage Unit": "per GB", "Amount in USD": 19.67},
    {"Description": "Secrets Manager", "Sub-Service": "Secrets", "Usage Quantity": "17", "Usage Unit": "per secret", "Amount in USD": 6.80},
    {"Description": "Secrets Manager", "Sub-Service": "API Requests", "Usage Quantity": "21336434", "Usage Unit": "per request", "Amount in USD": 106.68},
    {"Description": "GuardDuty", "Sub-Service": "Events Analyzed", "Usage Quantity": "22397628", "Usage Unit": "per event", "Amount in USD": 103.03},
    {"Description": "GuardDuty", "Sub-Service": "Events Analyzed Bytes", "Usage Quantity": "0.098", "Usage Unit": "per GB", "Amount in USD": 0.11},
    {"Description": "GuardDuty", "Sub-Service": "S3 Data Events Analyzed", "Usage Quantity": "2670883", "Usage Unit": "per event", "Amount in USD": 2.78},
    {"Description": "API Gateway", "Sub-Service": "REST API Requests", "Usage Quantity": "13599725", "Usage Unit": "per request", "Amount in USD": 50.32},
    {"Description": "API Gateway", "Sub-Service": "WebSocket Connection Minutes", "Usage Quantity": "8169370", "Usage Unit": "per connection minute", "Amount in USD": 2.33},
    {"Description": "API Gateway", "Sub-Service": "WebSocket Messages", "Usage Quantity": "36917985", "Usage Unit": "per message", "Amount in USD": 42.09},
    {"Description": "Virtual Private Cloud", "Sub-Service": "Public IPv4 Address (Idle)", "Usage Quantity": "1787.77", "Usage Unit": "per hour", "Amount in USD": 8.94},
    {"Description": "Virtual Private Cloud", "Sub-Service": "Public IPv4 Address (In-use)", "Usage Quantity": "1932.23", "Usage Unit": "per hour", "Amount in USD": 9.66},
    {"Description": "Virtual Private Cloud", "Sub-Service": "VPC Endpoint Data Processed", "Usage Quantity": "163.575", "Usage Unit": "per GB", "Amount in USD": 1.64},
    {"Description": "Virtual Private Cloud", "Sub-Service": "VPC Endpoint Hour", "Usage Quantity": "4464", "Usage Unit": "per hour", "Amount in USD": 53.57},
    {"Description": "Data Transfer", "Sub-Service": "Regional Data Transfer", "Usage Quantity": "679.676", "Usage Unit": "per GB", "Amount in USD": 6.80},
    {"Description": "Data Transfer", "Sub-Service": "Data Transfer Out", "Usage Quantity": "695.148", "Usage Unit": "per GB", "Amount in USD": 62.56},
    {"Description": "WAF", "Sub-Service": "Bot Control", "Usage Quantity": "1", "Usage Unit": "per month", "Amount in USD": 10.00},
    {"Description": "WAF", "Sub-Service": "Requests", "Usage Quantity": "884144", "Usage Unit": "per request", "Amount in USD": 0.53},
    {"Description": "WAF", "Sub-Service": "RuleV2", "Usage Quantity": "10", "Usage Unit": "per rule per month", "Amount in USD": 10.00},
    {"Description": "WAF", "Sub-Service": "WebACLV2", "Usage Quantity": "2", "Usage Unit": "per ACL per month", "Amount in USD": 10.00},
    {"Description": "WAF", "Sub-Service": "Bot Control", "Usage Quantity": "1", "Usage Unit": "per month", "Amount in USD": 10.00},
    {"Description": "WAF", "Sub-Service": "RuleV2", "Usage Quantity": "11", "Usage Unit": "per rule per month", "Amount in USD": 11.00},
    {"Description": "WAF", "Sub-Service": "WebACLV2", "Usage Quantity": "2", "Usage Unit": "per ACL per month", "Amount in USD": 10.00},
    {"Description": "Simple Email Service", "Sub-Service": "Emails Received", "Usage Quantity": "96023", "Usage Unit": "per email", "Amount in USD": 9.60},
    {"Description": "Simple Email Service", "Sub-Service": "Email Chunks Received", "Usage Quantity": "155217", "Usage Unit": "per chunk", "Amount in USD": 13.97},
    {"Description": "Simple Email Service", "Sub-Service": "Attachment Data", "Usage Quantity": "3.634", "Usage Unit": "per GB", "Amount in USD": 0.44},
    {"Description": "Simple Email Service", "Sub-Service": "Emails Sent", "Usage Quantity": "5539", "Usage Unit": "per recipient", "Amount in USD": 0.55},
    {"Description": "Simple Email Service", "Sub-Service": "Dedicated IPs", "Usage Quantity": "4386", "Usage Unit": "per IP", "Amount in USD": 0.35},
    {"Description": "Simple Email Service", "Sub-Service": "Subscription", "Usage Quantity": "1", "Usage Unit": "per month", "Amount in USD": 15.00},
    {"Description": "Step Functions", "Sub-Service": "State Transitions", "Usage Quantity": "1316995", "Usage Unit": "per state transition", "Amount in USD": 32.92},
    {"Description": "CodeBuild", "Sub-Service": "Build Minutes (g1.medium)", "Usage Quantity": "1924", "Usage Unit": "per minute", "Amount in USD": 19.24},
    {"Description": "CodeBuild", "Sub-Service": "Build Minutes (g1.small)", "Usage Quantity": "577", "Usage Unit": "per minute", "Amount in USD": 2.89},
    {"Description": "Security Hub", "Sub-Service": "Compliance Checks", "Usage Quantity": "18944", "Usage Unit": "per check", "Amount in USD": 18.94},
    {"Description": "Translate", "Sub-Service": "Text Translation", "Usage Quantity": "1029033", "Usage Unit": "per character", "Amount in USD": 15.44},
    {"Description": "Key Management Service", "Sub-Service": "KMS Keys", "Usage Quantity": "12.983", "Usage Unit": "per key per month", "Amount in USD": 12.98},
    {"Description": "Key Management Service", "Sub-Service": "KMS Requests", "Usage Quantity": "8812", "Usage Unit": "per request", "Amount in USD": 0.03},
    {"Description": "Config", "Sub-Service": "Configuration Items Recorded", "Usage Quantity": "2224", "Usage Unit": "per item", "Amount in USD": 6.67},
    {"Description": "CodePipeline", "Sub-Service": "Action Execution Minutes", "Usage Quantity": "2070", "Usage Unit": "per minute", "Amount in USD": 4.14},
    {"Description": "CodePipeline", "Sub-Service": "Active Pipelines", "Usage Quantity": "3", "Usage Unit": "per pipeline per month", "Amount in USD": 3.00},
    {"Description": "Amplify", "Sub-Service": "Build Duration", "Usage Quantity": "79.785", "Usage Unit": "per minute", "Amount in USD": 0.80},
    {"Description": "Amplify", "Sub-Service": "Hosting Compute Requests", "Usage Quantity": "78732", "Usage Unit": "per request", "Amount in USD": 0.02},
    {"Description": "Amplify", "Sub-Service": "Hosting Compute Duration", "Usage Quantity": "4025.001", "Usage Unit": "per GB-Second", "Amount in USD": 0.22},
    {"Description": "Amplify", "Sub-Service": "Bandwidth", "Usage Quantity": "0.633", "Usage Unit": "per GB", "Amount in USD": 0.09},
    {"Description": "CloudFront", "Sub-Service": "Data Transfer Out", "Usage Quantity": "30.941", "Usage Unit": "per GB", "Amount in USD": 2.63}  # Approximated usage based on cost
]

# Initialize session state with prefilled data
if 'pricing_data' not in st.session_state:
    st.session_state.pricing_data = PREFILLED_DATA.copy()
    st.session_state.entry_ids = {str(i): str(uuid.uuid4()) for i in range(len(PREFILLED_DATA))}

# Function to calculate cost based on service, usage, and rates
def calculate_cost(service, sub_service, usage_quantity, usage_unit):
    if service in AWS_PRICING_RATES:
        rate_info = AWS_PRICING_RATES[service]
        if isinstance(rate_info, dict) and sub_service in rate_info:
            rate = rate_info[sub_service]["rate"]
            try:
                usage = float(usage_quantity)
                return usage * rate
            except ValueError:
                return 0.0
        elif isinstance(rate_info, dict) and "rate" in rate_info:
            rate = rate_info["rate"]
            try:
                usage = float(usage_quantity)
                return usage * rate
            except ValueError:
                return 0.0
    return 0.0

# Function to flatten data for export
def flatten_data(data):
    flattened = []
    for item in data:
        flattened.append({
            "Description": item["Description"],
            "Sub-Service": item.get("Sub-Service", ""),
            "Usage Quantity": item.get("Usage Quantity", ""),
            "Usage Unit": item.get("Usage Unit", ""),
            "Amount in USD": item.get("Amount in USD", 0.0)
        })
    return flattened

# Function to get top-level services for chart
def get_top_level_services(data):
    services = {}
    for item in data:
        service = item["Description"]
        cost = item["Amount in USD"]
        if service in services:
            services[service] += cost
        else:
            services[service] = cost
    return pd.DataFrame([{"Service": k, "Cost": v} for k, v in services.items()])

# Streamlit app
st.set_page_config(page_title="AWS Pricing Calculator", layout="wide")
st.title("AWS Pricing Calculator")

# AWS Pricing Calculator Link
AWS_PRICING_CALCULATOR_URL = "https://calculator.aws/"
st.markdown(f"[Visit AWS Pricing Calculator]({AWS_PRICING_CALCULATOR_URL}) for official cost estimations.")

# Edit existing entries
st.subheader("Edit Existing Entries")
if st.session_state.pricing_data:
    edit_index = st.selectbox("Select Entry to Edit", 
                             [f"{i}: {item['Description']} - {item['Sub-Service'] or 'N/A'} (${item['Amount in USD']:.2f})" 
                              for i, item in enumerate(st.session_state.pricing_data)],
                             index=None,
                             placeholder="Select an entry...")
    
    if edit_index is not None:
        index = int(edit_index.split(":")[0])
        entry = st.session_state.pricing_data[index]
        with st.form(key=f"edit_form_{index}"):
            edit_service = st.selectbox("AWS Service", sorted(list(AWS_PRICING_RATES.keys())), 
                                       index=sorted(list(AWS_PRICING_RATES.keys())).index(entry["Description"]))
            edit_sub_service = ""
            if isinstance(AWS_PRICING_RATES[edit_service], dict) and "rate" not in AWS_PRICING_RATES[edit_service]:
                sub_service_options = sorted(list(AWS_PRICING_RATES[edit_service].keys()))
                edit_sub_service = st.selectbox("Sub-Service", sub_service_options, 
                                              index=sub_service_options.index(entry["Sub-Service"]) if entry["Sub-Service"] in sub_service_options else 0)
                edit_usage_unit = AWS_PRICING_RATES[edit_service][edit_sub_service]["unit"]
            else:
                edit_usage_unit = AWS_PRICING_RATES[edit_service]["unit"]
            
            edit_usage_quantity = st.text_input(f"Usage Quantity ({edit_usage_unit})", value=entry["Usage Quantity"])
            col1, col2 = st.columns(2)
            with col1:
                update_button = st.form_submit_button("Update Entry")
            with col2:
                delete_button = st.form_submit_button("Delete Entry")
            
            if update_button:
                try:
                    usage_quantity_float = float(edit_usage_quantity) if edit_usage_quantity else 0.0
                    cost = calculate_cost(edit_service, edit_sub_service, edit_usage_quantity, edit_usage_unit)
                    st.session_state.pricing_data[index] = {
                        "Description": edit_service,
                        "Sub-Service": edit_sub_service,
                        "Usage Quantity": edit_usage_quantity,
                        "Usage Unit": edit_usage_unit,
                        "Amount in USD": cost
                    }
                    st.success(f"Updated entry: {edit_service} - {edit_sub_service or 'N/A'}")
                except ValueError:
                    st.error("Please enter a valid numeric usage quantity.")
            
            if delete_button:
                st.session_state.pricing_data.pop(index)
                del st.session_state.entry_ids[str(index)]
                st.session_state.entry_ids = {str(i): v for i, v in enumerate(st.session_state.entry_ids.values())}
                st.success("Entry deleted.")
                st.rerun()

# Add new service
st.subheader("Add New Service Usage")
with st.form(key="service_form"):
    service = st.selectbox("Select AWS Service", sorted(list(AWS_PRICING_RATES.keys())))
    sub_service = ""
    if isinstance(AWS_PRICING_RATES[service], dict) and "rate" not in AWS_PRICING_RATES[service]:
        sub_service_options = sorted(list(AWS_PRICING_RATES[service].keys()))
        sub_service = st.selectbox("Select Sub-Service", sub_service_options)
        usage_unit = AWS_PRICING_RATES[service][sub_service]["unit"]
    else:
        usage_unit = AWS_PRICING_RATES[service]["unit"]
    
    usage_quantity = st.text_input(f"Enter Usage Quantity ({usage_unit})", "0")
    submit_button = st.form_submit_button("Add Service")

    if submit_button:
        try:
            usage_quantity_float = float(usage_quantity) if usage_quantity else 0.0
            cost = calculate_cost(service, sub_service, usage_quantity, usage_unit)
            entry_id = str(len(st.session_state.pricing_data))
            st.session_state.pricing_data.append({
                "Description": service,
                "Sub-Service": sub_service,
                "Usage Quantity": usage_quantity,
                "Usage Unit": usage_unit,
                "Amount in USD": cost
            })
            st.session_state.entry_ids[entry_id] = str(uuid.uuid4())
            st.success(f"Added {service} - {sub_service if sub_service else ''} with cost ${cost:.2f}")
        except ValueError:
            st.error("Please enter a valid numeric usage quantity.")

# Calculate total cost
total_cost = sum(item["Amount in USD"] for item in st.session_state.pricing_data)
st.header(f"Total Cost: ${total_cost:,.2f}")

# Sidebar for options
st.sidebar.title("Options")
search_query = st.sidebar.text_input("Search Services", "")
sort_by_cost = st.sidebar.checkbox("Sort by Cost (Descending)", value=True)
clear_data = st.sidebar.button("Clear All Data")

if clear_data:
    st.session_state.pricing_data = PREFILLED_DATA.copy()
    st.session_state.entry_ids = {str(i): str(uuid.uuid4()) for i in range(len(PREFILLED_DATA))}
    st.success("Data reset to prefilled values.")

# Filter and sort data
filtered_data = [item for item in st.session_state.pricing_data if search_query.lower() in item["Description"].lower()]
if sort_by_cost:
    filtered_data.sort(key=lambda x: x["Amount in USD"], reverse=True)

# Tabs for different views
tab1, tab2, tab3 = st.tabs(["Table View", "Cost Visualization", "Export"])

with tab1:
    st.subheader("Pricing Breakdown")
    if filtered_data:
        df = pd.DataFrame(filtered_data)
        st.dataframe(df, use_container_width=True, height=400)
    else:
        st.write("No data available. Add or edit services using the forms above.")

with tab2:
    st.subheader("Cost Distribution")
    if filtered_data:
        chart_df = get_top_level_services(filtered_data)
        if not chart_df.empty:
            fig = px.pie(chart_df, values="Cost", names="Service", title="Cost by Service")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.write("No data available for visualization.")
    else:
        st.write("No data available for visualization.")

with tab3:
    st.subheader("Export Data")
    if filtered_data:
        col1, col2 = st.columns(2)
        df = pd.DataFrame(flatten_data(filtered_data))

        with col1:
            csv_buffer = io.StringIO()
            df.to_csv(csv_buffer, index=False)
            st.download_button(
                label="Download as CSV",
                data=csv_buffer.getvalue(),
                file_name=f"aws_pricing_breakdown_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )

        with col2:
            excel_buffer = io.BytesIO()
            df.to_excel(excel_buffer, index=False, engine="openpyxl")
            st.download_button(
                label="Download as Excel",
                data=excel_buffer,
                file_name=f"aws_pricing_breakdown_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
    else:
        st.write("No data to export. Add or edit services using the forms above.")

# Instructions
st.markdown("""
### Instructions
- **Edit Entries**: Select an existing entry to update its service, sub-service, or usage quantity, or delete it.
- **Add Service**: Select a new AWS service, specify usage, and submit to calculate costs.
- **Search**: Use the sidebar to filter services by name.
- **Sort**: Check the box to sort by cost (descending).
- **Reset Data**: Use the sidebar button to reset to prefilled values.
- **Views**:
  - **Table View**: Displays all service details in a table.
  - **Cost Visualization**: Shows a pie chart of costs by service.
  - **Export**: Download the pricing breakdown as CSV or Excel.
- **AWS Pricing Calculator**: Use the link above for official AWS cost estimations.
""")