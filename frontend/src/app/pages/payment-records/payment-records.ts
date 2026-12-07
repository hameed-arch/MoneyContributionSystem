import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { ContributionService, Contribution, OtherIncome } from '../../services/contribution';
import { MemberService, Member } from '../../services/member';

@Component({
  selector: 'app-payment-records',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './payment-records.html',
  styleUrl: './payment-records.css'
})
export class PaymentRecords implements OnInit {
  contributions: Contribution[] = [];
  otherIncomes: OtherIncome[] = [];
  members: Member[] = [];
  loading = false;
  successMessage = '';
  errorMessage = '';

  // Other Income (Donations) Modal State
  showOtherModal = false;
  otherEditId: number | null = null;
  otherDonorName = '';
  otherAmount: number | null = null;
  otherDate = '';
  otherNotes = '';
  submittingOther = false;

  // Filters
  searchText = '';
  selectedMonth = '';
  selectedMemberId: number | '' = '';

  months: string[] = [
    'January', 'February', 'March', 'April', 'May', 'June',
    'July', 'August', 'September', 'October', 'November', 'December'
  ];

  // Edit Modal State
  showEditModal = false;
  editingId: number | null = null;
  editMemberId: number = 0;
  editMonth: string = '';
  editAmount: number = 0;
  editPaymentDate: string = '';
  editPaymentMode: string = 'UPI / Online';
  editTransactionId: string = '';
  submittingEdit = false;

  constructor(
    private contributionService: ContributionService,
    private memberService: MemberService
  ) {}

  ngOnInit(): void {
    this.loadData();
  }

  loadData(): void {
    this.loading = true;
    this.errorMessage = '';

    // Load members for filtering and edit dropdowns
    this.memberService.getMembers().subscribe({
      next: (mList) => {
        this.members = mList;
      },
      error: (err) => console.error('Failed to load members:', err)
    });

    // Load all contributions
    this.contributionService.getContributions().subscribe({
      next: (data) => {
        this.contributions = data;
        this.loading = false;
      },
      error: (err) => {
        console.error('Failed to load contributions:', err);
        this.errorMessage = 'Failed to load payment records. Ensure backend is running.';
        this.loading = false;
      }
    });

    // Load other incomes (donations)
    this.contributionService.getOtherIncomes().subscribe({
      next: (data) => {
        this.otherIncomes = data;
      },
      error: (err) => console.error('Failed to load other incomes:', err)
    });
  }

  get filteredOtherIncomes(): OtherIncome[] {
    const q = this.searchText.trim().toLowerCase();
    return this.otherIncomes.filter(o => {
      const matchesSearch = !q ||
        o.donor_name.toLowerCase().includes(q) ||
        (o.notes && o.notes.toLowerCase().includes(q));
      const matchesMonth = !this.selectedMonth ||
        this.selectedMonth === 'All Months' ||
        o.month.toLowerCase() === this.selectedMonth.toLowerCase();
      return matchesSearch && matchesMonth;
    });
  }

  get totalOtherIncomeAmount(): number {
    return this.filteredOtherIncomes.reduce((sum, o) => sum + Number(o.amount || 0), 0);
  }

  get totalCombinedVaravu(): number {
    return this.totalFilteredAmount + this.totalOtherIncomeAmount;
  }

  get overallVaravuTotal(): number {
    const cSum = this.contributions.reduce((s, c) => s + Number(c.amount || 0), 0);
    const oSum = this.otherIncomes.reduce((s, o) => s + Number(o.amount || 0), 0);
    return cSum + oSum;
  }

  get filteredContributions(): Contribution[] {
    const q = this.searchText.trim().toLowerCase();
    return this.contributions.filter(c => {
      // 1. Text Search on Member Name or Member Code
      const matchesSearch = !q ||
        c.member_name.toLowerCase().includes(q) ||
        (c.member_code && c.member_code.toLowerCase().includes(q));

      // 2. Month Filter
      const matchesMonth = !this.selectedMonth ||
        this.selectedMonth === 'All Months' ||
        c.month.toLowerCase() === this.selectedMonth.toLowerCase();

      // 3. Member Filter
      const matchesMember = !this.selectedMemberId ||
        c.member_id === Number(this.selectedMemberId);

      return matchesSearch && matchesMonth && matchesMember;
    });
  }

  get totalFilteredAmount(): number {
    return this.filteredContributions.reduce((sum, c) => sum + Number(c.amount || 0), 0);
  }

  resetFilters(): void {
    this.searchText = '';
    this.selectedMonth = '';
    this.selectedMemberId = '';
  }

  openEdit(c: Contribution): void {
    this.editingId = c.id;
    this.editMemberId = c.member_id;
    this.editMonth = c.month;
    this.editAmount = c.amount;
    this.editPaymentDate = c.payment_date;
    this.editPaymentMode = c.payment_mode || 'UPI / Online';
    this.editTransactionId = c.transaction_id || '';
    this.showEditModal = true;
  }

  closeEdit(): void {
    this.showEditModal = false;
    this.editingId = null;
  }

  saveEdit(): void {
    if (!this.editingId) return;

    if (!this.editAmount || this.editAmount <= 0) {
      alert('Amount must be greater than 0.');
      return;
    }

    if (!this.editPaymentDate) {
      alert('Payment date is required.');
      return;
    }

    this.submittingEdit = true;
    this.contributionService.updateContribution(this.editingId, {
      member_id: Number(this.editMemberId),
      month: this.editMonth,
      amount: Number(this.editAmount),
      payment_date: this.editPaymentDate,
      payment_mode: this.editPaymentMode,
      transaction_id: this.editTransactionId.trim() || undefined
    }).subscribe({
      next: () => {
        this.submittingEdit = false;
        this.closeEdit();
        this.showToast('Contribution updated successfully.');
        this.loadData();
      },
      error: (err) => {
        this.submittingEdit = false;
        console.error('Update failed:', err);
        const detail = err.error?.detail || 'Failed to update contribution.';
        alert(detail);
      }
    });
  }

  deleteContribution(id: number, memberName: string, month: string): void {
    const confirmed = confirm(
      `Are you sure you want to delete payment record #${id} for ${memberName} (${month})?`
    );
    if (!confirmed) return;

    this.contributionService.deleteContribution(id).subscribe({
      next: () => {
        this.showToast(`Payment record #${id} deleted.`);
        this.loadData();
      },
      error: (err) => {
        console.error('Failed to delete payment record:', err);
        alert('Failed to delete payment record.');
      }
    });
  }

  exportExcel(): void {
    this.contributionService.downloadExcel();
  }

  openAddOtherModal(): void {
    this.otherEditId = null;
    this.otherDonorName = '';
    this.otherAmount = null;
    const now = new Date();
    this.otherDate = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
    this.otherNotes = '';
    this.showOtherModal = true;
  }

  openEditOtherModal(o: OtherIncome): void {
    this.otherEditId = o.id;
    this.otherDonorName = o.donor_name;
    this.otherAmount = o.amount;
    this.otherDate = o.date;
    this.otherNotes = o.notes || '';
    this.showOtherModal = true;
  }

  closeOtherModal(): void {
    this.showOtherModal = false;
    this.otherEditId = null;
  }

  saveOtherIncome(): void {
    if (!this.otherDonorName.trim()) {
      alert('Donor name is required.');
      return;
    }
    if (!this.otherAmount || this.otherAmount <= 0) {
      alert('Amount must be greater than 0.');
      return;
    }
    if (!this.otherDate) {
      alert('Date is required.');
      return;
    }
    this.submittingOther = true;
    const payload = {
      donor_name: this.otherDonorName.trim(),
      amount: Number(this.otherAmount),
      date: this.otherDate,
      notes: this.otherNotes.trim() || undefined
    };
    const req$ = this.otherEditId
      ? this.contributionService.updateOtherIncome(this.otherEditId, payload)
      : this.contributionService.addOtherIncome(payload);
    req$.subscribe({
      next: () => {
        this.submittingOther = false;
        this.closeOtherModal();
        this.showToast(this.otherEditId ? 'Donation updated.' : 'Donation (Other Income) added.');
        this.loadData();
      },
      error: (err) => {
        this.submittingOther = false;
        alert(err.error?.detail || 'Failed to save donation.');
      }
    });
  }

  deleteOtherIncome(o: OtherIncome): void {
    if (!confirm(`Delete donation from "${o.donor_name}" (₹${o.amount})?`)) return;
    this.contributionService.deleteOtherIncome(o.id).subscribe({
      next: () => {
        this.showToast('Donation record deleted.');
        this.loadData();
      },
      error: () => alert('Failed to delete donation record.')
    });
  }

  private showToast(msg: string): void {
    this.successMessage = msg;
    setTimeout(() => {
      this.successMessage = '';
    }, 4000);
  }
}
