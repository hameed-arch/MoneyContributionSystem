import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { MemberService, Member } from '../../services/member';
import { ContributionService } from '../../services/contribution';

@Component({
  selector: 'app-contributions',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './contributions.html',
  styleUrl: './contributions.css'
})
export class Contributions implements OnInit {
  members: Member[] = [];
  months: string[] = [
    'January', 'February', 'March', 'April', 'May', 'June',
    'July', 'August', 'September', 'October', 'November', 'December'
  ];

  selectedMemberId: number | '' = '';
  selectedMonth = '';
  amount: number | null = 1000;
  paymentDate = '';
  paymentMode = 'UPI / Online';
  transactionId = '';

  submitting = false;
  successMessage = '';
  errorMessage = '';

  constructor(
    private memberService: MemberService,
    private contributionService: ContributionService
  ) {}

  ngOnInit(): void {
    this.loadMembers();
    this.setDefaultValues();
  }

  loadMembers(): void {
    this.memberService.getMembers(true).subscribe({
      next: (data) => {
        this.members = data;
      },
      error: (err) => {
        console.error('Failed to load members list:', err);
        this.errorMessage = 'Could not load members list. Make sure backend is running.';
      }
    });
  }

  setDefaultValues(): void {
    // Default to current month
    const monthNames = [
      'January', 'February', 'March', 'April', 'May', 'June',
      'July', 'August', 'September', 'October', 'November', 'December'
    ];
    const now = new Date();
    this.selectedMonth = monthNames[now.getMonth()];

    // Default to today's date formatted as YYYY-MM-DD
    const yyyy = now.getFullYear();
    const mm = String(now.getMonth() + 1).padStart(2, '0');
    const dd = String(now.getDate()).padStart(2, '0');
    this.paymentDate = `${yyyy}-${mm}-${dd}`;
  }

  saveContribution(): void {
    this.successMessage = '';
    this.errorMessage = '';

    // Validation
    if (!this.selectedMemberId) {
      this.errorMessage = 'Please select a member.';
      return;
    }
    if (!this.selectedMonth) {
      this.errorMessage = 'Please select a month.';
      return;
    }
    if (this.amount === null || this.amount === undefined || this.amount <= 0) {
      this.errorMessage = 'Amount must be greater than 0.';
      return;
    }
    if (!this.paymentDate) {
      this.errorMessage = 'Please select a payment date.';
      return;
    }

    this.submitting = true;
    this.contributionService.addContribution({
      member_id: Number(this.selectedMemberId),
      month: this.selectedMonth,
      amount: Number(this.amount),
      payment_date: this.paymentDate,
      payment_mode: this.paymentMode,
      transaction_id: this.transactionId.trim() || undefined
    }).subscribe({
      next: (res) => {
        this.submitting = false;
        this.successMessage = `Contribution of ₹${res.amount} for ${res.member_name} (${res.month}) saved successfully.`;
        // Reset member selection for next entry
        this.selectedMemberId = '';
        this.transactionId = '';
      },
      error: (err) => {
        this.submitting = false;
        console.error('Failed to save contribution:', err);
        if (err.status === 400 && err.error?.detail) {
          // E.g., "Contribution for this member and month already exists."
          this.errorMessage = err.error.detail;
        } else if (err.error?.detail) {
          this.errorMessage = err.error.detail;
        } else {
          this.errorMessage = 'Failed to save contribution. Please check backend connection.';
        }
      }
    });
  }

  resetForm(): void {
    this.selectedMemberId = '';
    this.setDefaultValues();
    this.amount = 1000;
    this.successMessage = '';
    this.errorMessage = '';
  }
}
