import jsPDF from 'jspdf';
import html2canvas from 'html2canvas';
import { Sale, StoreSettings } from '../types';
import { formatNumber } from './format';

// Escape any user-controlled text before it is interpolated into HTML (prevents XSS).
const esc = (value: unknown): string =>
  String(value ?? '').replace(/[&<>"']/g, (c) =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' } as Record<string, string>)[c]
  );

export async function generateInvoicePDF(sale: Sale, settings: StoreSettings) {
  const currency = settings.currencySymbol || 'DA';
  const isArabic = /[\u0600-\u06FF]/.test(sale.customerName) || /[\u0600-\u06FF]/.test(settings.storeName);
  const dir = isArabic ? 'rtl' : 'ltr';

  // Create an offscreen container for html2canvas
  const container = document.createElement('div');
  container.style.position = 'absolute';
  container.style.left = '-9999px';
  container.style.top = '-9999px';
  container.style.width = '794px'; // A4 width at 96DPI
  container.style.backgroundColor = '#ffffff';
  container.style.color = '#1e293b';
  container.style.fontFamily = "'Cairo', 'Segoe UI', Tahoma, sans-serif";
  container.style.padding = '32px';
  container.style.boxSizing = 'border-box';
  container.style.direction = dir;

  const titleText = isArabic ? 'فاتورة بيع / وصل تسليم' : 'FACTURE DE VENTE / BON DE LIVRAISON';
  const docDetailsTitle = isArabic ? 'تفاصيل الوثيقة' : 'DÉTAILS DOCUMENT';
  const customerTitle = isArabic ? 'بيانات الزبون' : 'CLIENT';
  const invNoLabel = isArabic ? 'رقم الفاتورة' : 'N° Facture';
  const dateLabel = isArabic ? 'التاريخ' : 'Date';
  const paymentLabel = isArabic ? 'طريقة الدفع' : 'Mode Paiement';
  const nameLabel = isArabic ? 'الاسم' : 'Nom';
  const statusLabel = isArabic ? 'الحالة' : 'Statut Facture';

  const colNum = isArabic ? 'الرقم' : 'N°';
  const colDesignation = isArabic ? 'التعيين / قطعة الغيار' : 'Désignation / Pièce Auto';
  const colOem = isArabic ? 'مرجع OEM' : 'Ref OEM';
  const colQty = isArabic ? 'الكمية' : 'Qté';
  const colPu = isArabic ? `سعر الوحدة (${esc(currency)})` : `P.U (${esc(currency)})`;
  const colTotal = isArabic ? `الإجمالي (${esc(currency)})` : `Total (${esc(currency)})`;

  const subtotalLabel = isArabic ? 'المجموع الفرعي :' : 'Sous-total :';
  const discountLabel = isArabic ? 'إجمالي الخصم :' : 'Remise totale :';
  const netPayableLabel = isArabic ? `الصافي للدفع (${esc(currency)}) :` : `Net à Payer (${esc(currency)}) :`;
  const paidLabel = isArabic ? `المبلغ المدفوع (${esc(currency)}) :` : `Montant Versé (${esc(currency)}) :`;
  const dueLabel = isArabic ? `المتبقي (دين) (${esc(currency)}) :` : `Reste à Payer (Crédit) :`;

  const footerStamp = isArabic ? 'ختم وتوقيع المحل:' : 'Cachet et Signature du Magasin:';
  const footerNote = isArabic ? 'البضاعة المباعة لا تُرد ولا تُستبدل بعد 7 أيام.' : 'Les marchandises vendues ne sont ni reprises ni échangées après 7 jours.';
  const footerGenerated = isArabic ? `تم إنشاء الوثيقة بواسطة Garage Manager DZ | شكراً لثقتكم!` : `Document généré par Garage Manager DZ | Merci de votre confiance !`;

  const formattedDate = new Date(sale.date).toLocaleDateString(isArabic ? 'ar-DZ' : 'fr-FR', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  });

  const rowsHtml = sale.items.map((item, idx) => `
    <tr style="background-color: ${idx % 2 === 1 ? '#f8fafc' : '#ffffff'}; border-bottom: 1px solid #e2e8f0;">
      <td style="padding: 8px 12px; text-align: center; font-size: 12px;">${idx + 1}</td>
      <td style="padding: 8px 12px; font-size: 12px; font-weight: 600;">${esc(item.partName)}</td>
      <td style="padding: 8px 12px; font-size: 11px; color: #64748b; direction: ltr; text-align: ${isArabic ? 'right' : 'left'};">${esc(item.referenceOEM || '-')}</td>
      <td style="padding: 8px 12px; text-align: center; font-size: 12px; font-weight: bold;">${item.quantity}</td>
      <td style="padding: 8px 12px; text-align: ${isArabic ? 'left' : 'right'}; font-size: 12px;">${formatNumber(item.unitPrice)} ${esc(currency)}</td>
      <td style="padding: 8px 12px; text-align: ${isArabic ? 'left' : 'right'}; font-size: 12px; font-weight: bold;">${formatNumber(item.totalPrice)} ${esc(currency)}</td>
    </tr>
  `).join('');

  container.innerHTML = `
    <div style="background-color: #1e3a8a; color: #ffffff; padding: 18px 24px; border-radius: 12px; display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px;">
      <div>
        <h1 style="margin: 0; font-size: 22px; font-weight: 800; letter-spacing: 0.5px;">${esc(settings.storeName)}</h1>
        <p style="margin: 4px 0 0 0; font-size: 12px; opacity: 0.9;">${titleText}</p>
      </div>
      <div style="text-align: ${isArabic ? 'left' : 'right'}; font-size: 11px; opacity: 0.95; line-height: 1.5;">
        <div><strong>Tél:</strong> ${esc(settings.phone)}</div>
        <div>${esc(settings.address)}, ${esc(settings.city)}</div>
        <div><strong>RC:</strong> ${esc(settings.rcNumber)} | <strong>NIF:</strong> ${esc(settings.nifNumber)}</div>
      </div>
    </div>

    <div style="display: flex; gap: 16px; margin-bottom: 24px;">
      <div style="flex: 1; background-color: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 14px;">
        <h3 style="margin: 0 0 8px 0; font-size: 12px; color: #1e3a8a; font-weight: 800; text-transform: uppercase;">${docDetailsTitle}</h3>
        <div style="font-size: 12px; line-height: 1.6; color: #334155;">
          <div><strong>${invNoLabel} :</strong> ${esc(sale.invoiceNumber)}</div>
          <div><strong>${dateLabel} :</strong> ${formattedDate}</div>
          <div><strong>${paymentLabel} :</strong> ${esc(sale.paymentMethod.toUpperCase().replace('_', ' '))}</div>
        </div>
      </div>

      <div style="flex: 1; background-color: #f8fafc; border: 1px solid #e2e8f0; border-radius: 10px; padding: 14px;">
        <h3 style="margin: 0 0 8px 0; font-size: 12px; color: #1e3a8a; font-weight: 800; text-transform: uppercase;">${customerTitle}</h3>
        <div style="font-size: 12px; line-height: 1.6; color: #334155;">
          <div><strong>${nameLabel} :</strong> ${esc(sale.customerName)}</div>
          <div><strong>${statusLabel} :</strong> ${esc(sale.status.toUpperCase())}</div>
          ${sale.notes ? `<div><strong>Note :</strong> ${esc(sale.notes)}</div>` : ''}
        </div>
      </div>
    </div>

    <table style="width: 100%; border-collapse: collapse; margin-bottom: 24px;">
      <thead>
        <tr style="background-color: #1e3a8a; color: #ffffff;">
          <th style="padding: 10px; font-size: 11px; text-align: center; border-radius: ${isArabic ? '0 6px 6px 0' : '6px 0 0 6px'};">${colNum}</th>
          <th style="padding: 10px; font-size: 11px; text-align: ${isArabic ? 'right' : 'left'};">${colDesignation}</th>
          <th style="padding: 10px; font-size: 11px; text-align: ${isArabic ? 'right' : 'left'};">${colOem}</th>
          <th style="padding: 10px; font-size: 11px; text-align: center;">${colQty}</th>
          <th style="padding: 10px; font-size: 11px; text-align: ${isArabic ? 'left' : 'right'};">${colPu}</th>
          <th style="padding: 10px; font-size: 11px; text-align: ${isArabic ? 'left' : 'right'}; border-radius: ${isArabic ? '6px 0 0 6px' : '0 6px 6px 0'};">${colTotal}</th>
        </tr>
      </thead>
      <tbody>
        ${rowsHtml}
      </tbody>
    </table>

    <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 32px;">
      <div style="width: 48%; padding-top: 8px;">
        <p style="margin: 0 0 4px 0; font-size: 11px; font-weight: 700; color: #334155;">${footerStamp}</p>
        <div style="height: 70px; border: 1px dashed #cbd5e1; border-radius: 8px; margin-bottom: 8px;"></div>
        <p style="margin: 0; font-size: 10px; color: #64748b; font-style: italic;">${footerNote}</p>
      </div>

      <div style="width: 46%; background-color: #f8fafc; border: 1px solid #cbd5e1; border-radius: 10px; padding: 14px;">
        <div style="display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 6px;">
          <span>${subtotalLabel}</span>
          <span style="font-weight: 600;">${formatNumber(sale.subtotal)} ${esc(currency)}</span>
        </div>
        <div style="display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 6px; color: #16a34a;">
          <span>${discountLabel}</span>
          <span>- ${formatNumber(sale.discountTotal)} ${esc(currency)}</span>
        </div>
        <div style="display: flex; justify-content: space-between; font-size: 14px; font-weight: 800; color: #1e3a8a; border-top: 1px solid #e2e8f0; padding-top: 8px; margin-bottom: 6px;">
          <span>${netPayableLabel}</span>
          <span>${formatNumber(sale.totalAmount)} ${esc(currency)}</span>
        </div>
        <div style="display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 4px;">
          <span>${paidLabel}</span>
          <span>${formatNumber(sale.paidAmount)} ${esc(currency)}</span>
        </div>
        ${sale.dueAmount > 0 ? `
          <div style="display: flex; justify-content: space-between; font-size: 12px; font-weight: 700; color: #dc2626; border-top: 1px dashed #fca5a5; padding-top: 4px;">
            <span>${dueLabel}</span>
            <span>${formatNumber(sale.dueAmount)} ${esc(currency)}</span>
          </div>
        ` : ''}
      </div>
    </div>

    <div style="border-top: 1px solid #e2e8f0; padding-top: 12px; text-align: center; font-size: 10px; color: #94a3b8;">
      ${footerGenerated}
    </div>
  `;

  document.body.appendChild(container);

  try {
    const canvas = await html2canvas(container, {
      scale: 2,
      useCORS: true,
      logging: false,
    });

    document.body.removeChild(container);

    const imgData = canvas.toDataURL('image/jpeg', 0.95);
    const pdf = new jsPDF('p', 'mm', 'a4');
    const pdfWidth = pdf.internal.pageSize.getWidth();
    const pdfHeight = (canvas.height * pdfWidth) / canvas.width;

    pdf.addImage(imgData, 'JPEG', 0, 0, pdfWidth, pdfHeight);
    pdf.save(`Facture_${esc(sale.invoiceNumber)}.pdf`);
  } catch (err) {
    console.error('PDF generation error:', err);
    if (document.body.contains(container)) {
      document.body.removeChild(container);
    }
  }
}
