import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
import simpy
import json
import math
from datetime import datetime

# Konfigurasi halaman
st.set_page_config(
    page_title="Simulasi Antrean M/M/2",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS untuk styling
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .info-box {
        background-color: #e8f4f8;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
    </style>
""", unsafe_allow_html=True)

# Header
st.markdown('<h1 class="main-header">📊 Dashboard Simulasi Antrean M/M/2</h1>', unsafe_allow_html=True)

# Sidebar
st.sidebar.title("⚙️ Mode Perhitungan")
mode = st.sidebar.radio(
    "Pilih Mode:",
    ["Perhitungan Statis (M/M/2)", "Simulasi Kejadian Diskrit (SimPy)"],
    help="Pilih metode perhitungan yang ingin digunakan"
)

# Load parameters dari file jika ada
try:
    with open('queue_parameters.json', 'r') as f:
        default_params = json.load(f)
        default_lambda = default_params.get('lambda_rate', 0.01)
        default_mu = default_params.get('mu_rate', 0.05)
except FileNotFoundError:
    default_lambda = 0.01
    default_mu = 0.05

# ============================================================================
# MODE 1: PERHITUNGAN STATIS (M/M/2)
# ============================================================================
if mode == "Perhitungan Statis (M/M/2)":
    st.sidebar.header("📝 Parameter Input")
    
    lambda_input = st.sidebar.number_input(
        "Laju Kedatangan (λ) per detik:",
        min_value=0.0001,
        max_value=1.0,
        value=default_lambda,
        step=0.001,
        format="%.6f",
        help="Rata-rata jumlah customer yang datang per detik"
    )
    
    mu_input = st.sidebar.number_input(
        "Laju Pelayanan (μ) per detik:",
        min_value=0.0001,
        max_value=1.0,
        value=default_mu,
        step=0.001,
        format="%.6f",
        help="Rata-rata jumlah customer yang dilayani per detik per server"
    )
    
    num_servers = st.sidebar.number_input(
        "Jumlah Server (s):",
        min_value=1,
        max_value=10,
        value=2,
        step=1,
        help="Jumlah server yang tersedia"
    )
    
    # Perhitungan M/M/s
    rho = lambda_input / (num_servers * mu_input)  # Utilization
    
    if rho >= 1:
        st.error("⚠️ Sistem tidak stabil! ρ (utilisasi) harus < 1")
        st.info("Saran: Tingkatkan jumlah server atau laju pelayanan (μ)")
    else:
        # Perhitungan probabilitas P0 (probabilitas sistem kosong)
        # Untuk M/M/s: P0 = [Σ(n=0 to s-1) (λ/μ)^n/n! + (λ/μ)^s/(s!*(1-ρ))]^-1
        sum_term = 0
        for n in range(num_servers):
            sum_term += (lambda_input / mu_input) ** n / math.factorial(n)
        
        p0_denominator = sum_term + ((lambda_input / mu_input) ** num_servers) / (math.factorial(num_servers) * (1 - rho))
        p0 = 1 / p0_denominator
        
        # Rata-rata jumlah customer dalam sistem (L)
        l_numerator = (lambda_input / mu_input) ** num_servers * rho
        l_denominator = math.factorial(num_servers) * (1 - rho) ** 2
        L = p0 * (l_numerator / l_denominator) + (lambda_input / mu_input)
        
        # Rata-rata jumlah customer dalam antrean (Lq)
        Lq = L - (lambda_input / mu_input)
        
        # Rata-rata waktu dalam sistem (W) - menggunakan Little's Law
        W = L / lambda_input if lambda_input > 0 else 0
        
        # Rata-rata waktu tunggu dalam antrean (Wq)
        Wq = Lq / lambda_input if lambda_input > 0 else 0
        
        # Tampilkan hasil
        st.header("📈 Hasil Perhitungan M/M/" + str(num_servers))
        
        # Metrik utama
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                "W (Waktu dalam Sistem)",
                f"{W:.2f} detik",
                help="Rata-rata waktu total yang dihabiskan customer dalam sistem (menunggu + dilayani)"
            )
        
        with col2:
            st.metric(
                "Wq (Waktu Tunggu)",
                f"{Wq:.2f} detik",
                help="Rata-rata waktu yang dihabiskan customer menunggu dalam antrean"
            )
        
        with col3:
            st.metric(
                "ρ (Utilisasi)",
                f"{rho:.4f}",
                delta=f"{(rho*100):.2f}%",
                help="Tingkat utilisasi server (harus < 1 untuk sistem stabil)"
            )
        
        with col4:
            st.metric(
                "L (Customer dalam Sistem)",
                f"{L:.2f}",
                help="Rata-rata jumlah customer dalam sistem (antrean + sedang dilayani)"
            )
        
        # Informasi tambahan
        st.markdown("---")
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown('<div class="info-box">', unsafe_allow_html=True)
            st.subheader("📊 Informasi Metrik")
            st.write(f"**Lq (Customer dalam Antrean):** {Lq:.2f}")
            st.write(f"**P0 (Probabilitas Sistem Kosong):** {p0:.4f}")
            st.write(f"**λ (Laju Kedatangan):** {lambda_input:.6f} per detik ({lambda_input*3600:.2f} per jam)")
            st.write(f"**μ (Laju Pelayanan):** {mu_input:.6f} per detik ({mu_input*3600:.2f} per jam)")
            st.markdown('</div>', unsafe_allow_html=True)
        
        with col2:
            st.markdown('<div class="info-box">', unsafe_allow_html=True)
            st.subheader("📚 Penjelasan")
            st.write("""
            **W (Waktu dalam Sistem):** Rata-rata waktu total dari saat customer masuk hingga selesai dilayani.
            
            **Wq (Waktu Tunggu):** Rata-rata waktu yang dihabiskan customer menunggu sebelum dilayani.
            
            **ρ (Utilisasi):** Proporsi waktu server sibuk. Sistem stabil jika ρ < 1.
            
            **L (Customer dalam Sistem):** Rata-rata jumlah customer dalam sistem (antrean + sedang dilayani).
            """)
            st.markdown('</div>', unsafe_allow_html=True)

# ============================================================================
# MODE 2: SIMULASI KEJADIAN DISKRIT (SIMPY)
# ============================================================================
else:
    st.sidebar.header("📝 Parameter Simulasi")
    
    lambda_sim = st.sidebar.number_input(
        "Laju Kedatangan (λ) per detik:",
        min_value=0.0001,
        max_value=1.0,
        value=default_lambda,
        step=0.001,
        format="%.6f",
        key="lambda_sim"
    )
    
    mu_sim = st.sidebar.number_input(
        "Laju Pelayanan (μ) per detik:",
        min_value=0.0001,
        max_value=1.0,
        value=default_mu,
        step=0.001,
        format="%.6f",
        key="mu_sim"
    )
    
    num_servers_sim = st.sidebar.number_input(
        "Jumlah Server:",
        min_value=1,
        max_value=10,
        value=2,
        step=1,
        key="num_servers_sim"
    )
    
    sim_duration = st.sidebar.number_input(
        "Durasi Simulasi (detik):",
        min_value=100,
        max_value=10000,
        value=1000,
        step=100,
        help="Total waktu simulasi yang akan dijalankan"
    )
    
    # Distribusi untuk inter-arrival dan service time
    st.sidebar.subheader("Distribusi")
    arrival_dist = st.sidebar.selectbox(
        "Distribusi Inter-arrival Time:",
        ["Exponential", "Uniform", "Normal"],
        help="Distribusi waktu antar kedatangan"
    )
    
    service_dist = st.sidebar.selectbox(
        "Distribusi Service Time:",
        ["Exponential", "Uniform", "Normal"],
        help="Distribusi waktu pelayanan"
    )
    
    # Parameter distribusi uniform/normal
    if arrival_dist == "Uniform":
        arrival_min = st.sidebar.number_input("Min Inter-arrival (detik):", value=1.0, key="arr_min")
        arrival_max = st.sidebar.number_input("Max Inter-arrival (detik):", value=10.0, key="arr_max")
    
    if service_dist == "Uniform":
        service_min = st.sidebar.number_input("Min Service Time (detik):", value=1.0, key="serv_min")
        service_max = st.sidebar.number_input("Max Service Time (detik):", value=5.0, key="serv_max")
    
    if arrival_dist == "Normal":
        arrival_mean = st.sidebar.number_input("Mean Inter-arrival (detik):", value=1/lambda_sim, key="arr_mean")
        arrival_std = st.sidebar.number_input("Std Inter-arrival (detik):", value=0.5, key="arr_std")
    
    if service_dist == "Normal":
        service_mean = st.sidebar.number_input("Mean Service Time (detik):", value=1/mu_sim, key="serv_mean")
        service_std = st.sidebar.number_input("Std Service Time (detik):", value=0.3, key="serv_std")
    
    # Tombol run simulasi
    if st.sidebar.button("🚀 Jalankan Simulasi", type="primary"):
        # Fungsi untuk generate inter-arrival time
        def get_inter_arrival_time():
            if arrival_dist == "Exponential":
                return np.random.exponential(1/lambda_sim) if lambda_sim > 0 else 0
            elif arrival_dist == "Uniform":
                return np.random.uniform(arrival_min, arrival_max)
            else:  # Normal
                return max(0.1, np.random.normal(arrival_mean, arrival_std))
        
        # Fungsi untuk generate service time
        def get_service_time():
            if service_dist == "Exponential":
                return np.random.exponential(1/mu_sim) if mu_sim > 0 else 0
            elif service_dist == "Uniform":
                return np.random.uniform(service_min, service_max)
            else:  # Normal
                return max(0.1, np.random.normal(service_mean, service_std))
        
        # Simulasi dengan SimPy
        env = simpy.Environment()
        server = simpy.Resource(env, capacity=num_servers_sim)
        
        # Data tracking
        queue_lengths = []
        queue_times = []
        arrival_times = []
        service_times = []
        waiting_times = []
        system_times = []
        
        def customer(env, name, server):
            """Process untuk setiap customer"""
            arrival_time = env.now
            arrival_times.append(arrival_time)
            
            # Track queue length saat ini
            queue_length = len(server.queue)
            queue_lengths.append((env.now, queue_length))
            
            with server.request() as req:
                # Tunggu sampai mendapat server
                yield req
                
                # Waktu mulai dilayani
                service_start = env.now
                waiting_time = service_start - arrival_time
                waiting_times.append(waiting_time)
                
                # Update queue length
                queue_lengths.append((env.now, len(server.queue)))
                
                # Service time
                service_time = get_service_time()
                service_times.append(service_time)
                yield env.timeout(service_time)
                
                # Waktu selesai
                finish_time = env.now
                system_time = finish_time - arrival_time
                system_times.append(system_time)
        
        def customer_generator(env, server):
            """Generate customer sesuai inter-arrival time"""
            customer_id = 0
            while True:
                customer_id += 1
                inter_arrival = get_inter_arrival_time()
                yield env.timeout(inter_arrival)
                env.process(customer(env, f'Customer {customer_id}', server))
        
        # Jalankan simulasi
        env.process(customer_generator(env, server))
        
        with st.spinner("🔄 Menjalankan simulasi..."):
            env.run(until=sim_duration)
        
        # Analisis hasil
        if waiting_times and system_times:
            avg_waiting_time = np.mean(waiting_times)
            avg_system_time = np.mean(system_times)
            avg_service_time = np.mean(service_times)
            
            # Perhitungan statis untuk perbandingan
            rho_static = lambda_sim / (num_servers_sim * mu_sim)
            if rho_static < 1:
                # Perhitungan M/M/s (sama seperti mode statis)
                sum_term = 0
                for n in range(num_servers_sim):
                    sum_term += (lambda_sim / mu_sim) ** n / math.factorial(n)
                p0_denominator = sum_term + ((lambda_sim / mu_sim) ** num_servers_sim) / (math.factorial(num_servers_sim) * (1 - rho_static))
                p0 = 1 / p0_denominator
                l_numerator = (lambda_sim / mu_sim) ** num_servers_sim * rho_static
                l_denominator = math.factorial(num_servers_sim) * (1 - rho_static) ** 2
                L = p0 * (l_numerator / l_denominator) + (lambda_sim / mu_sim)
                Lq = L - (lambda_sim / mu_sim)
                W_static = L / lambda_sim if lambda_sim > 0 else 0
                Wq_static = Lq / lambda_sim if lambda_sim > 0 else 0
            else:
                Wq_static = float('inf')
                W_static = float('inf')
            
            # Tampilkan hasil
            st.header("📊 Hasil Simulasi")
            
            # Metrik utama
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric(
                    "W (Waktu dalam Sistem)",
                    f"{avg_system_time:.2f} detik",
                    delta=f"{avg_system_time - W_static:.2f}" if W_static != float('inf') else "N/A",
                    help="Rata-rata waktu dalam sistem dari simulasi"
                )
            
            with col2:
                st.metric(
                    "Wq (Waktu Tunggu)",
                    f"{avg_waiting_time:.2f} detik",
                    delta=f"{avg_waiting_time - Wq_static:.2f}" if Wq_static != float('inf') else "N/A",
                    help="Rata-rata waktu tunggu dari simulasi"
                )
            
            with col3:
                st.metric(
                    "Total Customer",
                    len(waiting_times),
                    help="Jumlah customer yang dilayani selama simulasi"
                )
            
            with col4:
                st.metric(
                    "Rata-rata Service Time",
                    f"{avg_service_time:.2f} detik",
                    help="Rata-rata waktu pelayanan"
                )
            
            # Perbandingan dengan perhitungan statis
            st.markdown("---")
            st.subheader("📈 Perbandingan dengan Perhitungan Statis M/M/" + str(num_servers_sim))
            
            comparison_df = pd.DataFrame({
                'Metrik': ['W (Waktu dalam Sistem)', 'Wq (Waktu Tunggu)'],
                'Simulasi': [avg_system_time, avg_waiting_time],
                'Perhitungan Statis': [W_static if W_static != float('inf') else None, 
                                       Wq_static if Wq_static != float('inf') else None],
                'Selisih': [
                    avg_system_time - W_static if W_static != float('inf') else None,
                    avg_waiting_time - Wq_static if Wq_static != float('inf') else None
                ]
            })
            
            st.dataframe(comparison_df, use_container_width=True)
            
            # Visualisasi
            st.markdown("---")
            st.subheader("📊 Visualisasi Hasil")
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Grafik panjang antrean seiring waktu
                if queue_lengths:
                    queue_df = pd.DataFrame(queue_lengths, columns=['Time', 'Queue Length'])
                    fig_queue = px.line(
                        queue_df, 
                        x='Time', 
                        y='Queue Length',
                        title='Panjang Antrean Seiring Waktu',
                        labels={'Time': 'Waktu (detik)', 'Queue Length': 'Panjang Antrean'}
                    )
                    fig_queue.update_layout(
                        height=400,
                        showlegend=False,
                        plot_bgcolor='rgba(0,0,0,0)',
                        paper_bgcolor='rgba(0,0,0,0)'
                    )
                    st.plotly_chart(fig_queue, use_container_width=True)
            
            with col2:
                # Histogram waktu tunggu
                if waiting_times:
                    fig_wait = px.histogram(
                        x=waiting_times,
                        nbins=30,
                        title='Histogram Waktu Tunggu',
                        labels={'x': 'Waktu Tunggu (detik)', 'count': 'Frekuensi'}
                    )
                    fig_wait.add_vline(
                        x=avg_waiting_time,
                        line_dash="dash",
                        line_color="red",
                        annotation_text=f"Mean: {avg_waiting_time:.2f}s"
                    )
                    fig_wait.update_layout(
                        height=400,
                        showlegend=False,
                        plot_bgcolor='rgba(0,0,0,0)',
                        paper_bgcolor='rgba(0,0,0,0)'
                    )
                    st.plotly_chart(fig_wait, use_container_width=True)
            
            # Statistik tambahan
            st.markdown("---")
            st.subheader("📋 Statistik Detail")
            
            stats_df = pd.DataFrame({
                'Metrik': [
                    'Waktu Tunggu (Min)', 'Waktu Tunggu (Max)', 'Waktu Tunggu (Std)',
                    'Waktu dalam Sistem (Min)', 'Waktu dalam Sistem (Max)', 'Waktu dalam Sistem (Std)',
                    'Service Time (Min)', 'Service Time (Max)', 'Service Time (Std)'
                ],
                'Nilai': [
                    np.min(waiting_times), np.max(waiting_times), np.std(waiting_times),
                    np.min(system_times), np.max(system_times), np.std(system_times),
                    np.min(service_times), np.max(service_times), np.std(service_times)
                ]
            })
            
            st.dataframe(stats_df, use_container_width=True)
            
        else:
            st.warning("⚠️ Simulasi tidak menghasilkan data. Coba ubah parameter atau perpanjang durasi simulasi.")
    
    else:
        st.info("👈 Klik tombol 'Jalankan Simulasi' di sidebar untuk memulai simulasi")

# Footer
st.markdown("---")
st.markdown(
    "<div style='text-align: center; color: #666; padding: 1rem;'>"
    "Simulasi Antrean M/M/2 - Tugas Besar Pemodelan"
    "</div>",
    unsafe_allow_html=True
)
