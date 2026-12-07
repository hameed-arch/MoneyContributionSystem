import { Component, Output, EventEmitter } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterLink, RouterLinkActive } from '@angular/router';
import { ContributionService } from '../../services/contribution';

@Component({
  selector: 'app-sidebar',
  standalone: true,
  imports: [CommonModule, RouterLink, RouterLinkActive],
  templateUrl: './sidebar.html',
  styleUrl: './sidebar.css',
})
export class Sidebar {
  @Output() closeSidebar = new EventEmitter<void>();

  constructor(private contributionService: ContributionService) {}

  onLinkClick(): void {
    this.closeSidebar.emit();
  }

  exportExcel(): void {
    this.contributionService.downloadExcel();
    this.closeSidebar.emit();
  }
}
