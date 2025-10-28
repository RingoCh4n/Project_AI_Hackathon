// static/js/script.js

document.addEventListener('DOMContentLoaded', function() {
    // --- Variabel Elemen DOM ---
    const asnDropdownItems = document.querySelectorAll('.select-asn');
    const selectedAsnNameSpan = document.getElementById('selectedAsnName');
    const selectedUserIdInput = document.getElementById('selectedUserId');
    const asnLeadText = document.getElementById('asnLeadText');
    const skpArea = document.getElementById('skpArea');
    const skpAsnNameSpan = document.getElementById('skpAsnName');
    // const skpPeriodeSpan = document.getElementById('skpPeriode'); // Jika perlu
    const skpListUtamaDiv = document.getElementById('skpListUtama');
    const skpListTambahanDiv = document.getElementById('skpListTambahan');
    const skpLoadingDiv = document.getElementById('skpLoading');
    const skpErrorDiv = document.getElementById('skpError');
    const inputAsnLabel = document.getElementById('inputAsnLabel');
    const evidenceInput = document.getElementById('evidenceInput');
    const fileInput = document.getElementById('evidenceFile');
    const uploadButton = document.getElementById('uploadButton');
    const processButton = document.getElementById('processButton');
    const uploadStatusDiv = document.getElementById('uploadStatus');
    const outputDiv = document.getElementById('aiOutput');
    const analysisList = document.getElementById('analysisList');
    const loadingSpinner = document.getElementById('loadingSpinner');
    const outputPlaceholder = document.getElementById('outputPlaceholder');
    const errorMessageDiv = document.getElementById('errorMessage');

    // Chart instances (to destroy later if needed)
    let hasilKerjaChartInstance = null;
    let perilakuChartInstance = null;

    // --- Fungsi State Input Bukti ---
    function setEvidenceInputState(enabled) {
        evidenceInput.disabled = !enabled;
        fileInput.disabled = !enabled;
        uploadButton.disabled = !enabled;
        processButton.disabled = !enabled;
        evidenceInput.placeholder = enabled ? "Tempelkan teks bukti ATAU unggah file di atas..." : "Pilih ASN terlebih dahulu...";
        // Clear inputs when disabled
        if(!enabled) {
            evidenceInput.value = '';
            fileInput.value = ''; // Reset file input
            uploadStatusDiv.style.display = 'none';
            uploadStatusDiv.innerHTML = '';
        }
    }

    // --- Fungsi Memuat SKP ---
    async function loadAsnSKP(userId, userName) {
        skpArea.style.display = 'block';
        skpArea.classList.remove('animate__fadeOut'); // Hapus animasi keluar jika ada
        skpArea.classList.add('animate__fadeIn');
        skpAsnNameSpan.textContent = ` ${userName}`;
        skpLoadingDiv.style.display = 'block';
        // Reset list (hapus item lama, sisakan header)
        while (skpListUtamaDiv.children.length > 1) skpListUtamaDiv.removeChild(skpListUtamaDiv.lastChild);
        while (skpListTambahanDiv.children.length > 1) skpListTambahanDiv.removeChild(skpListTambahanDiv.lastChild);
        skpErrorDiv.style.display = 'none';

        try {
            const response = await fetch(`/get_skp/${userId}`);
            if (!response.ok) throw new Error(`Gagal memuat SKP: ${response.statusText}`);
            const skpData = await response.json();

            if (skpData.length === 0) {
                 const noDataHtml = '<div class="list-group-item text-muted fst-italic">Belum ada data SKP untuk periode ini.</div>';
                 skpListUtamaDiv.insertAdjacentHTML('beforeend', noDataHtml);
                 skpListTambahanDiv.insertAdjacentHTML('beforeend', noDataHtml);
            } else {
                let hasUtama = false, hasTambahan = false;
                 skpData.forEach(skp => {
                     const skpHtml = `
                         <a href="#" class="list-group-item list-group-item-action animate__animated animate__fadeInUp" style="animation-delay: ${skpData.indexOf(skp) * 0.05}s;" data-skp-id="${skp.id}">
                             <p class="mb-1 fw-bold">${skp.rencana_hasil_kerja}</p>
                             <small class="text-muted">Ekspektasi: ${skp.ekspektasi || '-'}</small>
                         </a>`;
                     if (skp.jenis === 'utama') {
                         skpListUtamaDiv.insertAdjacentHTML('beforeend', skpHtml);
                         hasUtama = true;
                     } else {
                         skpListTambahanDiv.insertAdjacentHTML('beforeend', skpHtml);
                         hasTambahan = true;
                     }
                 });
                 const noDataMsg = (jenis) => `<div class="list-group-item text-muted fst-italic">Belum ada data SKP ${jenis}.</div>`;
                 if (!hasUtama) skpListUtamaDiv.insertAdjacentHTML('beforeend', noDataMsg('Utama'));
                 if (!hasTambahan) skpListTambahanDiv.insertAdjacentHTML('beforeend', noDataMsg('Tambahan'));
            }
            setEvidenceInputState(true);
            inputAsnLabel.textContent = `untuk ${userName}`;
        } catch (error) {
            console.error("Error loading SKP:", error);
            skpErrorDiv.textContent = `Gagal memuat data SKP: ${error.message}`;
            skpErrorDiv.style.display = 'block';
            setEvidenceInputState(false);
            inputAsnLabel.textContent = '';
        } finally {
            skpLoadingDiv.style.display = 'none';
        }
    }

    // --- Event Listener Dropdown ASN ---
    asnDropdownItems.forEach(item => {
        item.addEventListener('click', function(event) {
             event.preventDefault();
             const userId = this.getAttribute('data-user-id');
             const userName = this.textContent.split(' (')[0];
             if (userId) {
                 selectedUserIdInput.value = userId;
                 selectedAsnNameSpan.textContent = userName;
                 asnLeadText.textContent = `Analisis kinerja ${userName} berbasis bukti dengan dukungan AI.`;
                 loadAsnSKP(userId, userName);
                 resetAIOutput();
             } else {
                 selectedUserIdInput.value = '';
                 selectedAsnNameSpan.textContent = 'Pilih ASN';
                 asnLeadText.textContent = 'Pilih ASN dari dropdown untuk melihat detail kinerjanya.';
                 skpArea.style.display = 'none';
                 // skpArea.classList.remove('animate__fadeIn'); // Optional: Add fade out animation class
                 // skpArea.classList.add('animate__fadeOut');
                 setEvidenceInputState(false);
                 inputAsnLabel.textContent = '';
                 resetAIOutput();
             }
        });
    });

    // --- Fungsi Reset Output AI ---
    function resetAIOutput(){
          analysisList.style.display = 'none';
          errorMessageDiv.style.display = 'none';
          errorMessageDiv.textContent = '';
          outputPlaceholder.style.display = 'block';
          outputPlaceholder.textContent = 'Hasil analisis AI akan muncul di sini...';
          outputDiv.classList.remove('animate__animated', 'animate__pulseFast', 'animate__headShake');
          // Reset nilai di list
          document.getElementById('sentiment').textContent = 'N/A';
          document.getElementById('keywords').textContent = 'N/A';
          document.getElementById('related_skp_text').textContent = 'N/A';
          document.getElementById('related_skp_id').value = '';
          document.getElementById('kompetensi').textContent = 'N/A';
          // Reset badge colors and styles
          document.getElementById('sentiment').className = 'badge rounded-pill bg-secondary';
          document.getElementById('related_skp_text').className = 'text-end text-muted fst-italic small mt-1 mb-0';
          document.getElementById('keywords').className = 'text-muted small mt-1 mb-0';
          document.getElementById('kompetensi').className = 'text-muted small mt-1 mb-0';
    }

    // --- Fungsi Analisis AI Teks ---
    async function handleProcessAI() {
        const textInput = evidenceInput.value.trim();
        const userId = selectedUserIdInput.value;
        if (!userId || !textInput) { alert(!userId ? 'Pilih ASN dulu!' : 'Masukkan teks bukti!'); return; }

        loadingSpinner.style.display = 'flex';
        resetAIOutput();
        outputPlaceholder.style.display = 'none';

        try {
            const response = await fetch('/process_evidence', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text: textInput, user_id: userId }),
            });
             if (!response.ok) {
                 const errorData = await response.json().catch(() => ({ description: `HTTP error! status: ${response.status}` }));
                 throw new Error(errorData.description || `HTTP error! status: ${response.status}`);
             }
            const data = await response.json();
            displayAIResults(data);

        } catch (error) {
            console.error('Error fetching AI analysis:', error);
            errorMessageDiv.textContent = `Error Analisis: ${error.message || 'Gagal terhubung.'}`;
            errorMessageDiv.style.display = 'block';
            outputDiv.classList.add('animate__headShake'); // Add error animation class
        } finally {
            loadingSpinner.style.display = 'none';
        }
    }

    // --- Fungsi Upload & Ekstrak File ---
     async function handleUploadAndExtract() {
         const file = fileInput.files[0];
         const userId = selectedUserIdInput.value;
         if (!userId || !file) { showUploadStatus(!userId ? 'Pilih ASN dulu!' : 'Pilih file!', 'warning'); return; }

         showUploadStatus(`Mengunggah '${file.name}' & mengekstrak...`, 'info', true);
         resetAIOutput();
         outputPlaceholder.style.display = 'none';

         const formData = new FormData();
         formData.append('evidenceFile', file);
         formData.append('user_id', userId);

         try {
             const response = await fetch('/upload_extract', { method: 'POST', body: formData });
             const data = await response.json();

             // Handle potential errors even with extracted text
             let hasCriticalError = !response.ok && !data.extracted_text; // Critical if no text and error status
             let hasNonCriticalError = data.error || data.db_error || (data.ai_result && data.ai_result.error);

             if(data.extracted_text) {
                 evidenceInput.value = data.extracted_text;
                 showUploadStatus(`Ekstraksi dari '${file.name}' berhasil. ${data.ai_result && !data.ai_result.error ? 'Hasil AI tersedia.' : ''}`, 'success');
                 evidenceInput.classList.add('animate__animated', 'animate__flash');
                 setTimeout(() => evidenceInput.classList.remove('animate__animated', 'animate__flash'), 1000);
             } else if (hasCriticalError) {
                  throw new Error(data.error || `HTTP error! status: ${response.status}`); // Throw if text extraction failed completely
             }

             // Display AI results or errors
             if (data.ai_result && !data.ai_result.error) {
                 displayAIResults(data.ai_result);
             } else {
                 // Show placeholder or specific errors
                 outputPlaceholder.style.display = 'block'; // Show placeholder if no AI result
                 if (data.ai_result && data.ai_result.error) {
                      errorMessageDiv.textContent = `Peringatan AI: ${data.ai_result.error}`;
                      errorMessageDiv.style.display = 'block';
                      outputPlaceholder.style.display = 'none';
                 } else if (!data.ai_result && !data.error && !data.db_error) { // If only text extraction worked
                       outputPlaceholder.textContent = 'Teks berhasil diekstrak. Klik tombol analisis untuk memproses.';
                 }
                  if (data.db_error) {
                       errorMessageDiv.textContent += (errorMessageDiv.textContent ? " | " : "") + `DB Error: ${data.db_error}`;
                       errorMessageDiv.style.display = 'block';
                       outputPlaceholder.style.display = 'none';
                  }
                  if(errorMessageDiv.style.display === 'block'){
                      outputDiv.classList.add('animate__headShake');
                  }
             }

         } catch (error) {
             console.error('Error uploading/extracting file:', error);
             showUploadStatus(`Error: ${error.message || 'Gagal mengunggah/ekstrak file.'}`, 'danger');
             errorMessageDiv.textContent = `Upload Error: ${error.message || 'Gagal.'}`;
             errorMessageDiv.style.display = 'block';
             outputPlaceholder.style.display = 'none';
             outputDiv.classList.add('animate__headShake');
         } finally {
               // Auto-hide success/info status after a delay
                const existingAlert = uploadStatusDiv.querySelector('.alert');
                if (existingAlert && (existingAlert.classList.contains('alert-success') || existingAlert.classList.contains('alert-info'))) {
                    setTimeout(() => {
                         // Use Bootstrap's dismiss functionality if available, otherwise just hide
                         const alertInstance = bootstrap.Alert.getInstance(existingAlert);
                         if (alertInstance) {
                             alertInstance.close();
                         } else {
                              uploadStatusDiv.style.display = 'none';
                              uploadStatusDiv.innerHTML = '';
                         }
                    }, 5000); // Hide after 5 seconds
                } else if (!existingAlert) {
                      uploadStatusDiv.style.display = 'none';
                      uploadStatusDiv.innerHTML = '';
                }
         }
     }

    // --- Fungsi Menampilkan Hasil AI ---
    function displayAIResults(data) {
        document.getElementById('sentiment').textContent = data.sentiment || 'N/A';
        document.getElementById('keywords').textContent = (data.keywords || ['N/A']).join(', ');
        document.getElementById('related_skp_text').textContent = data.related_skp_prediction_text || 'N/A';
        document.getElementById('related_skp_id').value = data.related_skp_prediction_id || '';
        document.getElementById('kompetensi').textContent = (data.kompetensi_terdeteksi || ['N/A']).join(', ');

        // Styling badge sentimen
        const sentimentBadge = document.getElementById('sentiment');
        sentimentBadge.className = 'badge rounded-pill';
        const sentimentLower = (data.sentiment || '').toLowerCase();
        if (sentimentLower === 'positive') sentimentBadge.classList.add('bg-success-subtle', 'text-success-emphasis', 'border', 'border-success-subtle');
        else if (sentimentLower === 'negative') sentimentBadge.classList.add('bg-danger-subtle', 'text-danger-emphasis', 'border', 'border-danger-subtle');
        else if (sentimentLower === 'neutral') sentimentBadge.classList.add('bg-info-subtle', 'text-info-emphasis', 'border', 'border-info-subtle');
        else sentimentBadge.classList.add('bg-secondary-subtle', 'text-secondary-emphasis', 'border', 'border-secondary-subtle'); // Default or error

        // Styling teks SKP terkait & lainnya
        const applyStyle = (elementId, textContent, defaultClass, highlightClass = '') => {
            const element = document.getElementById(elementId);
            element.textContent = textContent || 'N/A';
            element.className = defaultClass; // Reset class
             if (textContent && textContent !== 'N/A' && textContent !== 'Tidak Terkait Langsung (prediksi)' && textContent !== 'Tidak ditemukan' && textContent !== 'Tidak terdeteksi') {
                 if (highlightClass) element.classList.add(highlightClass);
                 element.classList.remove('text-muted', 'fst-italic');
             } else {
                  element.classList.add('text-muted', 'fst-italic');
             }
        };
        applyStyle('keywords', (data.keywords || []).join(', '), 'small mt-1 mb-0');
        applyStyle('related_skp_text', data.related_skp_prediction_text, 'small mt-1 mb-0', 'fw-medium');
        applyStyle('kompetensi', (data.kompetensi_terdeteksi || []).join(', '), 'small mt-1 mb-0');


        analysisList.style.display = 'block';
        outputPlaceholder.style.display = 'none';
        errorMessageDiv.style.display = 'none';
        outputDiv.classList.add('animate__pulseFast'); // Add pulse animation class
    }

    // --- Fungsi showUploadStatus ---
    function showUploadStatus(message, type = 'info', loading = false) {
        // ... (Implementasi sama, pastikan ada class mb-0 di alert) ...
         uploadStatusDiv.innerHTML = `
             <div class="alert alert-${type} d-flex align-items-center alert-dismissible fade show py-1 px-2 mb-0" role="alert">
                  ${loading ? '<div class="spinner-border spinner-border-sm me-2" role="status"><span class="visually-hidden">Loading...</span></div>' : `<i class="bi bi-${type === 'success' ? 'check-circle-fill' : type === 'danger' || type === 'warning' ? 'exclamation-triangle-fill' : 'info-circle-fill'} me-2"></i>`}
                 <small>${message}</small>
                 <button type="button" class="btn-close btn-sm p-2" data-bs-dismiss="alert" aria-label="Close"></button>
             </div>
         `;
         uploadStatusDiv.style.display = 'block';
         // Trigger animation
         const alertElement = uploadStatusDiv.querySelector('.alert');
         alertElement.classList.add('animate__animated', 'animate__fadeIn');
    }

    // --- Tambahkan Event Listeners ---
    if (processButton) { processButton.addEventListener('click', handleProcessAI); }
    if (uploadButton) { uploadButton.addEventListener('click', handleUploadAndExtract); }
    if (fileInput) { fileInput.addEventListener('change', () => { uploadStatusDiv.style.display = 'none'; uploadStatusDiv.innerHTML = ''; }); }

    // --- Inisialisasi Grafik (Contoh Data Statis) ---
    function initCharts() {
        // Hancurkan chart lama jika ada
        if (hasilKerjaChartInstance) hasilKerjaChartInstance.destroy();
        if (perilakuChartInstance) perilakuChartInstance.destroy();

        const chartColors = { /* ... (definisi warna sama) ... */
             blue: 'rgba(54, 162, 235, 0.8)', green: 'rgba(75, 192, 192, 0.8)', red: 'rgba(255, 99, 132, 0.8)',
             orange: 'rgba(255, 159, 64, 0.8)', purple: 'rgba(153, 102, 255, 0.8)', grey: 'rgba(201, 203, 207, 0.8)',
             yellow: 'rgba(255, 205, 86, 0.8)'
        };
        const ctxHasilKerja = document.getElementById('hasilKerjaChart')?.getContext('2d'); // Tambah getContext
        if (ctxHasilKerja) {
            hasilKerjaChartInstance = new Chart(ctxHasilKerja, {
                type: 'line',
                data: {
                    labels: ['Triwulan 1', 'Triwulan 2', 'Triwulan 3', 'Triwulan 4'],
                    datasets: [{
                        label: 'Rating Hasil Kerja (Contoh)',
                        data: [2, 2.2, 2.8, 2.5],
                        borderColor: chartColors.blue,
                        backgroundColor: 'rgba(54, 162, 235, 0.1)',
                        tension: 0.3, fill: true, pointRadius: 5, pointHoverRadius: 7, pointBackgroundColor: '#fff', pointBorderColor: chartColors.blue
                    }]
                },
                options: {
                     responsive: true, maintainAspectRatio: false, // Agar lebih fleksibel
                     scales: { y: { beginAtZero: true, max: 3.5, ticks: { /* callback sama */ } } },
                     plugins: { legend: { display: false } } // Sembunyikan legenda
                 }
            });
        }
        const ctxPerilaku = document.getElementById('perilakuChart')?.getContext('2d'); // Tambah getContext
         if (ctxPerilaku) {
             perilakuChartInstance = new Chart(ctxPerilaku, {
                 type: 'doughnut',
                 data: {
                     labels: ['Orientasi Pelayanan', 'Akuntabel', 'Kompeten', 'Harmonis', 'Loyal', 'Adaptif', 'Kolaboratif'],
                     datasets: [{
                         label: 'Jumlah Bukti (Contoh)', data: [12, 10, 8, 9, 11, 7, 13],
                         backgroundColor: Object.values(chartColors),
                         hoverOffset: 10, borderWidth: 2, borderColor: '#fff'
                     }]
                 },
                 options: {
                      responsive: true, maintainAspectRatio: false, // Agar lebih fleksibel
                      plugins: { legend: { position: 'right' } } // Pindah legenda ke kanan
                  }
             });
         }
    }


    // --- Inisialisasi Awal ---
    setEvidenceInputState(false);
    initCharts(); // Panggil fungsi inisialisasi chart

}); // Akhir DOMContentLoaded