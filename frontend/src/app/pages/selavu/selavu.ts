import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { SelavuService, Selavu, SelavuSummary } from '../../services/selavu';

@Component({
  selector: 'app-selavu',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './selavu.html',
  styleUrl: './selavu.css'
})
export class SelavuPage implements OnInit {
  records: Selavu[] = [];
  summary: SelavuSummary = {
    total_selavu: 0,
    current_month_selavu: 0,
    current_month_name: 'Current Month',
    available_balance: 0,
    records_count: 0
  };

  loading = false;
  successMessage = '';
  errorMessage = '';

  // Filters
  searchText = '';
  selectedMonth = '';
  selectedReason = '';

  months: string[] = [
    'January', 'February', 'March', 'April', 'May', 'June',
    'July', 'August', 'September', 'October', 'November', 'December'
  ];

  reasons = [
    { value: 'medical', label: 'Medical / மருத்துவம்' },
    { value: 'education', label: 'Education / கல்வி' },
    { value: 'emergency', label: 'Emergency / அவசரம்' },
    { value: 'other', label: 'Other / பிற' }
  ];

  paymentModes = ['Cash', 'UPI / Online', 'Bank Transfer', 'Cheque'];

  // Add / Edit Modal
  showModal = false;
  editMode = false;
  editingId: number | null = null;
  formDate = '';
  formRecipient = '';
  formPhone = '';
  formReason = 'medical';
  formAmount: number | null = null;
  formOriginalAmount = 0;
  formPaymentMode = 'Cash';
  formReference = '';
  formNotes = '';
  submitting = false;

  constructor(private selavuService: SelavuService) {}

  ngOnInit(): void {
    this.loadData();
  }

  loadData(): void {
    this.loading = true;
    this.errorMessage = '';

    this.selavuService.getSummary().subscribe({
      next: (s) => (this.summary = s),
      error: (err) => console.error('Failed to load Selavu summary:', err)
    });

    this.selavuService.getSelavuList().subscribe({
      next: (data) => {
        this.records = data;
        this.loading = false;
      },
      error: (err) => {
        console.error('Failed to load Selavu records:', err);
        this.errorMessage = 'Failed to load Selavu records. Ensure backend is running.';
        this.loading = false;
      }
    });
  }

  get filteredRecords(): Selavu[] {
    const q = this.searchText.trim().toLowerCase();
    return this.records.filter(r => {
      const matchesSearch = !q ||
        r.recipient_name.toLowerCase().includes(q) ||
        (r.phone && r.phone.toLowerCase().includes(q)) ||
        (r.reference_number && r.reference_number.toLowerCase().includes(q)) ||
        (r.notes && r.notes.toLowerCase().includes(q));

      const matchesMonth = !this.selectedMonth ||
        r.month.toLowerCase() === this.selectedMonth.toLowerCase();

      const matchesReason = !this.selectedReason ||
        r.reason.toLowerCase() === this.selectedReason.toLowerCase();

      return matchesSearch && matchesMonth && matchesReason;
    });
  }

  get totalFilteredSelavu(): number {
    return this.filteredRecords.reduce((sum, r) => sum + Number(r.amount || 0), 0);
  }

  get effectiveAvailableBalance(): number {
    return this.summary.available_balance + (this.editMode ? this.formOriginalAmount : 0);
  }

  get exceedsBalance(): boolean {
    if (!this.formAmount || this.formAmount <= 0) return false;
    return Number(this.formAmount) > this.effectiveAvailableBalance;
  }

  resetFilters(): void {
    this.searchText = '';
    this.selectedMonth = '';
    this.selectedReason = '';
  }

  private todayStr(): string {
    const now = new Date();
    const yyyy = now.getFullYear();
    const mm = String(now.getMonth() + 1).padStart(2, '0');
    const dd = String(now.getDate()).padStart(2, '0');
    return `${yyyy}-${mm}-${dd}`;
  }

  openAddModal(): void {
    this.editMode = false;
    this.editingId = null;
    this.formDate = this.todayStr();
    this.formRecipient = '';
    this.formPhone = '';
    this.formReason = 'medical';
    this.formAmount = null;
    this.formOriginalAmount = 0;
    this.formPaymentMode = 'Cash';
    this.formReference = '';
    this.formNotes = '';
    this.showModal = true;
  }

  openEditModal(item: Selavu): void {
    this.editMode = true;
    this.editingId = item.id;
    this.formDate = item.date;
    this.formRecipient = item.recipient_name;
    this.formPhone = item.phone || '';
    this.formReason = item.reason;
    this.formAmount = item.amount;
    this.formOriginalAmount = item.amount;
    this.formPaymentMode = item.payment_mode || 'Cash';
    this.formReference = item.reference_number || '';
    this.formNotes = item.notes || '';
    this.showModal = true;
  }

  closeModal(): void {
    this.showModal = false;
    this.editingId = null;
  }

  saveSelavu(): void {
    if (!this.formDate) {
      alert('Please select a date.');
      return;
    }
    if (!this.formRecipient.trim()) {
      alert('Please enter the recipient name.');
      return;
    }
    if (!this.formAmount || this.formAmount <= 0) {
      alert('Amount must be greater than 0.');
      return;
    }

    if (this.exceedsBalance) {
      const ok = confirm(
        `Warning: Payout amount (₹${this.formAmount}) exceeds available balance (₹${this.effectiveAvailableBalance.toFixed(2)}). Do you still want to save?`
      );
      if (!ok) return;
    }

    this.submitting = true;
    const payload = {
      date: this.formDate,
      recipient_name: this.formRecipient.trim(),
      phone: this.formPhone.trim() || undefined,
      reason: this.formReason,
      amount: Number(this.formAmount),
      payment_mode: this.formPaymentMode,
      reference_number: this.formReference.trim() || undefined,
      notes: this.formNotes.trim() || undefined
    };

    const req$ = this.editMode && this.editingId
      ? this.selavuService.updateSelavu(this.editingId, payload)
      : this.selavuService.addSelavu(payload);

    req$.subscribe({
      next: () => {
        this.submitting = false;
        this.closeModal();
        this.showToast(this.editMode ? 'Selavu record updated.' : 'Selavu record saved.');
        this.loadData();
      },
      error: (err) => {
        this.submitting = false;
        console.error('Failed to save Selavu:', err);
        alert(err.error?.detail || 'Failed to save Selavu record.');
      }
    });
  }

  deleteSelavu(item: Selavu): void {
    const confirmed = confirm(
      `Delete Selavu record #${item.id} for "${item.recipient_name}" (₹${item.amount})?`
    );
    if (!confirmed) return;

    this.selavuService.deleteSelavu(item.id).subscribe({
      next: () => {
        this.showToast(`Selavu record #${item.id} deleted.`);
        this.loadData();
      },
      error: (err) => {
        console.error('Failed to delete Selavu:', err);
        alert('Failed to delete Selavu record.');
      }
    });
  }

  reasonLabel(reason: string): string {
    const found = this.reasons.find(r => r.value === reason);
    return found ? found.label : reason;
  }

  private showToast(msg: string): void {
    this.successMessage = msg;
    setTimeout(() => {
      this.successMessage = '';
    }, 4000);
  }
}
