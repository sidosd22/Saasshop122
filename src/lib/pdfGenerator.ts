import jsPDF from 'jspdf';
import html2canvas from 'html2canvas';
import { Sale } from '../types';
import { formatCurrency, formatDate } from './format';

export async function generateSalePDF(sale: Sale, storeName: string): Promise<void> {
  const element = document.getElementById(`invoice-${sale.id}`);
  if (!element) {
    console.error('Invoice element not found');
    return;
  }

  try {
    const canvas = await html2canvas(element, {
      scale: 2,
      useCORS: true,
      logging: false,
    });

    const imgData = canvas.toDataURL('image/png');
    const pdf = new jsPDF('p', 'mm', 'a4');
    const imgWidth = 210;
    const imgHeight = (canvas.height * imgWidth) / canvas.width;

    pdf.addImage(imgData, 'PNG', 0, 0, imgWidth, imgHeight);
    pdf.save(`${sale.invoiceNumber}.pdf`);
  } catch (error) {
    console.error('Error generating PDF:', error);
  }
}

export function generateInvoiceHTML(
  sale: Sale,
  storeName: string,
  storeAddress: string,
  storePhone: string
): string {
  const subtotal = sale.subtotal || 0;
  const discount = sale.discountTotal || 0;
  const total = sale.totalAmount || 0;
  const paid = sale.paidAmount || 0;
  const due = sale.dueAmount || 0;

  return `
    <div id="invoice-${sale.id}" style="padding: 20px; font-family: Arial, sans-serif; background: white;">
      <div style="text-align: center; margin-bottom: 20px; border-bottom: 2px solid #333; padding-bottom: 15px;">
        <h1 style="margin: 0; color: #333;">${storeName}</h1>
        <p style="margin: 5px 0; color: #666;">${storeAddress}</p>
        <p style="margin: 5px 0; color: #666;">${storePhone}</p>
      </div>

      <div style="margin-bottom: 20px;">
        <div style="display: flex; justify-content: space-between; margin-bottom: 10px;">
          <div>
            <strong>Invoice #:</strong> ${sale.invoiceNumber}
          </div>
          <div>
            <strong>Date:</strong> ${formatDate(sale.date)}
          </div>
        </div>
        <div style="display: flex; justify-content: space-between;">
          <div>
            <strong>Customer:</strong> ${sale.customerName}
          </div>
          <div>
            <strong>Payment:</strong> ${sale.paymentMethod}
          </div>
        </div>
      </div>

      <table style="width: 100%; border-collapse: collapse; margin-bottom: 20px;">
        <thead>
          <tr style="background-color: #f0f0f0; border-bottom: 2px solid #333;">
            <th style="padding: 10px; text-align: left;">Part Name</th>
            <th style="padding: 10px; text-align: center;">Qty</th>
            <th style="padding: 10px; text-align: right;">Unit Price</th>
            <th style="padding: 10px; text-align: right;">Total</th>
          </tr>
        </thead>
        <tbody>
          ${sale.items
            .map(
              (item) => `
            <tr style="border-bottom: 1px solid #ddd;">
              <td style="padding: 10px;">${item.partName}</td>
              <td style="padding: 10px; text-align: center;">${item.quantity}</td>
              <td style="padding: 10px; text-align: right;">${formatCurrency(item.unitPrice)}</td>
              <td style="padding: 10px; text-align: right;">${formatCurrency(item.totalPrice)}</td>
            </tr>
          `
            )
            .join('')}
        </tbody>
      </table>

      <div style="margin-left: auto; width: 300px; margin-bottom: 20px;">
        <div style="display: flex; justify-content: space-between; padding: 10px 0; border-bottom: 1px solid #ddd;">
          <strong>Subtotal:</strong>
          <span>${formatCurrency(subtotal)}</span>
        </div>
        ${discount > 0
          ? `
          <div style="display: flex; justify-content: space-between; padding: 10px 0; color: green;">
            <strong>Discount:</strong>
            <span>-${formatCurrency(discount)}</span>
          </div>
        `
          : ''}
        <div style="display: flex; justify-content: space-between; padding: 10px 0; border-top: 2px solid #333; border-bottom: 2px solid #333; font-weight: bold;">
          <span>TOTAL:</span>
          <span>${formatCurrency(total)}</span>
        </div>
        ${paid > 0
          ? `
          <div style="display: flex; justify-content: space-between; padding: 10px 0;">
            <strong>Paid:</strong>
            <span>${formatCurrency(paid)}</span>
          </div>
        `
          : ''}
        ${due > 0
          ? `
          <div style="display: flex; justify-content: space-between; padding: 10px 0; color: red;">
            <strong>Due:</strong>
            <span>${formatCurrency(due)}</span>
          </div>
        `
          : ''}
      </div>

      <div style="text-align: center; color: #999; font-size: 12px; margin-top: 20px; border-top: 1px solid #ddd; padding-top: 10px;">
        <p>Thank you for your business!</p>
        <p>This is a computer generated invoice. No signature required.</p>
      </div>
    </div>
  `;
}
