import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ContributionService, StatementResponse } from '../../services/contribution';

@Component({
  selector: 'app-statements',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './statements.html',
  styleUrl: './statements.css'
})
export class StatementsPage implements OnInit {
  statement: StatementResponse | null = null;
  selectedYear: number = new Date().getFullYear();
  loading = true;
  errorMessage = '';

  constructor(private contributionService: ContributionService) {}

  ngOnInit(): void {
    this.loadStatements();
  }

  loadStatements(): void {
    this.loading = true;
    this.errorMessage = '';
    this.contributionService.getStatements(this.selectedYear).subscribe({
      next: (data) => {
        this.statement = data;
        this.selectedYear = data.selected_year;
        this.loading = false;
      },
      error: (err) => {
        console.error('Failed to load statements:', err);
        this.errorMessage = 'Failed to load financial statements. Ensure backend is running.';
        this.loading = false;
      }
    });
  }

  onYearChange(): void {
    this.loadStatements();
  }

  exportExcel(): void {
    this.contributionService.downloadExcel();
  }
}
