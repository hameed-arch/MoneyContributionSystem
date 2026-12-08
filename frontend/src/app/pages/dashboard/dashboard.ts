import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { ContributionService, DashboardStats } from '../../services/contribution';
import { environment } from '../../../environments/environment';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './dashboard.html',
  styleUrl: './dashboard.css',
})
export class Dashboard implements OnInit {
  stats: DashboardStats = {
    total_members: 0,
    opening_balance: 0,
    total_contributions: 0,
    total_other_income: 0,
    total_varavu: 0,
    total_selavu: 0,
    current_balance: 0,
    current_month_collection: 0,
    current_month_selavu: 0,
    carried_forward: 0,
    payments_recorded: 0,
    current_month_name: 'Current Month'
  };

  loading = true;
  errorMessage = '';
  successMessage = '';

  // Opening Balance Modal
  showOpeningModal = false;
  openingBalanceInput: number = 0;
  savingOpening = false;

  constructor(private contributionService: ContributionService) {}

  ngOnInit(): void {
    this.loadStats();
  }

  loadStats(): void {
    this.loading = true;
    this.errorMessage = '';
    this.contributionService.getDashboardStats().subscribe({
      next: (data) => {
        this.stats = data;
        this.loading = false;
      },
      error: (err) => {
        console.error('Failed to load dashboard statistics:', err);
        this.errorMessage = `Unable to connect to the backend API (${environment.apiBaseUrl}). Please ensure the backend server is running.`;
        this.loading = false;
      }
    });
  }

  openOpeningModal(): void {
    this.openingBalanceInput = this.stats.opening_balance || 0;
    this.showOpeningModal = true;
  }

  closeOpeningModal(): void {
    this.showOpeningModal = false;
  }

  saveOpeningBalance(): void {
    this.savingOpening = true;
    this.contributionService.setOpeningBalance(Number(this.openingBalanceInput || 0)).subscribe({
      next: () => {
        this.savingOpening = false;
        this.showOpeningModal = false;
        this.successMessage = 'Opening balance updated successfully.';
        setTimeout(() => (this.successMessage = ''), 4000);
        this.loadStats();
      },
      error: (err) => {
        this.savingOpening = false;
        console.error('Failed to save opening balance:', err);
        alert('Failed to update opening balance.');
      }
    });
  }

  exportExcel(): void {
    this.contributionService.downloadExcel();
  }
}
