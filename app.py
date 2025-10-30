from flask import Flask, render_template, request, send_file
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet
import io, base64
from datetime import datetime
import os

app = Flask(__name__)

@app.route('/')
def form():
    return render_template('form.html')

@app.route('/submit', methods=['POST'])
def submit():
    # Ambil data dari form
    data = {
        'nama_pengirim': request.form['nama_pengirim'],
        'instansi_pengirim': request.form['instansi_pengirim'],
        'jenis_barang': request.form['jenis_barang'],
        'uraian': request.form['uraian'],
        'nama_penyerah': request.form['nama_penyerah'],
        'instansi_penyerah': request.form['instansi_penyerah'],
        'tanggal_pengirim': request.form['tanggal_pengirim'],
        'nama_penerima': request.form['nama_penerima'],
        'instansi_penerima': request.form['instansi_penerima'],
        'tanggal_penerima': request.form['tanggal_penerima'],
        'ttd_pengirim': request.form['ttd_pengirim'],
        'ttd_penerima': request.form['ttd_penerima'],
    }

    # Buat buffer PDF
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=50, leftMargin=50, topMargin=40, bottomMargin=40)
    elements = []

    styles = getSampleStyleSheet()
    title_style = styles["Title"]
    normal_style = styles["Normal"]

    # 🏛️ Logo Mercu Buana
    logo_path = os.path.join("static", "img", "logo_mercu.png")
    if os.path.exists(logo_path):
        logo = Image(logo_path, width=400, height=200)  # ukuran sesuai permintaan
        logo.hAlign = 'CENTER'
        elements.append(logo)
        elements.append(Spacer(1, 12))

    # 🧾 Judul
    elements.append(Paragraph("<b>TANDA TERIMA LPPM</b>", title_style))
    elements.append(Spacer(1, 12))

    # 🗂️ Data utama
    data_table = [
        ["Sudah diterima dari", data['nama_pengirim']],
        ["Instansi Pengirim", data['instansi_pengirim']],
        ["Jenis Barang", data['jenis_barang']],
        ["Uraian", data['uraian']],
    ]

    table = Table(data_table, colWidths=[150, 350])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
        ('GRID', (0, 0), (-1, -1), 0.8, colors.black),
        ('FONT', (0, 0), (-1, -1), 'Helvetica', 10),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    elements.append(table)
    elements.append(Spacer(1, 20))

    # 🖋️ Konversi Base64 ke BytesIO
    def base64_to_bytesio(b64_string):
        try:
            header, encoded = b64_string.split(",", 1)
        except ValueError:  # jika tanpa header
            encoded = b64_string
        img_data = base64.b64decode(encoded)
        return io.BytesIO(img_data)

    try:
        img_pengirim_io = base64_to_bytesio(data['ttd_pengirim'])
        img_penerima_io = base64_to_bytesio(data['ttd_penerima'])
    except Exception as e:
        print("Gagal muat tanda tangan:", e)
        img_pengirim_io = None
        img_penerima_io = None

    # 🧾 Tabel tanda tangan
    tanda_tangan_table = [
        [
            Paragraph("<b>Diserahkan oleh</b>", normal_style),
            Paragraph("<b>Diterima oleh</b>", normal_style)
        ],
        [
            Image(img_pengirim_io, width=120, height=60) if img_pengirim_io else Paragraph("Tidak ada tanda tangan", normal_style),
            Image(img_penerima_io, width=120, height=60) if img_penerima_io else Paragraph("Tidak ada tanda tangan", normal_style),
        ],
        [
            Paragraph(f"Nama : {data['nama_penyerah']}", normal_style),
            Paragraph(f"Nama : {data['nama_penerima']}", normal_style)
        ],
        [
            Paragraph(f"Instansi : {data['instansi_penyerah']}", normal_style),
            Paragraph(f"Instansi : {data['instansi_penerima']}", normal_style)
        ],
        [
            Paragraph(f"Tanggal : {data['tanggal_pengirim']}", normal_style),
            Paragraph(f"Tanggal : {data['tanggal_penerima']}", normal_style)
        ],
    ]

    tanda_tangan = Table(tanda_tangan_table, colWidths=[250, 250])
    tanda_tangan.setStyle(TableStyle([
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (0, 1), (-1, 1), 'CENTER'),
        ('BOTTOMPADDING', (0, 1), (-1, 1), 10),
    ]))
    elements.append(tanda_tangan)
    elements.append(Spacer(1, 20))

    # Footer
    footer = Paragraph(f"<i>Dibuat otomatis pada {datetime.now().strftime('%d %B %Y %H:%M:%S')}</i>", styles["Italic"])
    elements.append(footer)

    # ✅ Build PDF
    doc.build(elements)
    buffer.seek(0)

    # =========================
    # Simpan PDF ke folder pdf_archive dengan nama file dari nama pengirim + tanggal
    # =========================
    archive_folder = "pdf_archive"
    if not os.path.exists(archive_folder):
        os.makedirs(archive_folder)

    nama_pengirim_sanitized = data['nama_pengirim'].replace(" ", "_")  # ganti spasi dengan underscore
    tanggal_now = datetime.now().strftime('%Y%m%d')
    filename = f"Tanda_Terima_{nama_pengirim_sanitized}_{tanggal_now}.pdf"
    pdf_path = os.path.join(archive_folder, filename)

    # Simpan PDF di server
    with open(pdf_path, "wb") as f:
        f.write(buffer.getbuffer())
    # =========================

    # Kirim PDF ke user tetap bisa download dengan nama yang sama
    return send_file(
        buffer, 
        as_attachment=True, 
        download_name=filename,
        mimetype='application/pdf'
    )

if __name__ == '__main__':
    app.run(debug=True)
