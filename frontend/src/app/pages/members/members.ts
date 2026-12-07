import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { MemberService, Member } from '../../services/member';

@Component({
  selector: 'app-members',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './members.html',
  styleUrl: './members.css'
})
export class Members implements OnInit {
  members: Member[] = [];
  searchText = '';
  loading = false;
  successMessage = '';
  errorMessage = '';

  // Filters
  showRemoved = false;

  // Form State
  showForm = false;
  editMode = false;
  editingMemberId: number | null = null;
  memberCode = '';
  memberName = '';
  phone = '';
  submitting = false;

  // Remove Modal State
  showRemoveModal = false;
  removingMember: Member | null = null;
  removalReason = '';
  submittingRemove = false;

  constructor(private memberService: MemberService) {}

  ngOnInit(): void {
    this.loadMembers();
  }

  loadMembers(): void {
    this.loading = true;
    this.errorMessage = '';
    this.memberService.getMembers().subscribe({
      next: (data) => {
        this.members = data;
        this.loading = false;
      },
      error: (err) => {
        console.error('Error fetching members:', err);
        this.errorMessage = 'Failed to load members. Please ensure FastAPI backend is running.';
        this.loading = false;
      }
    });
  }

  get missingCodeMembersCount(): number {
    return this.members.filter(m => !m.member_code || !m.member_code.trim()).length;
  }

  get filteredMembers(): Member[] {
    const q = this.searchText.trim().toLowerCase();
    return this.members.filter(m => {
      const isRemoved = m.status === 'Removed';
      if (!this.showRemoved && isRemoved) return false;
      if (!q) return true;
      return (
        m.name.toLowerCase().includes(q) ||
        (m.member_code && m.member_code.toLowerCase().includes(q)) ||
        (m.phone && m.phone.toLowerCase().includes(q))
      );
    });
  }

  openAddForm(): void {
    this.editMode = false;
    this.editingMemberId = null;
    this.memberCode = '';
    this.memberName = '';
    this.phone = '';
    this.showForm = true;
  }

  openEditForm(member: Member): void {
    this.editMode = true;
    this.editingMemberId = member.id;
    this.memberCode = member.member_code || '';
    this.memberName = member.name;
    this.phone = member.phone || '';
    this.showForm = true;
  }

  closeForm(): void {
    this.showForm = false;
    this.editMode = false;
    this.editingMemberId = null;
    this.memberCode = '';
    this.memberName = '';
    this.phone = '';
  }

  saveMember(): void {
    const trimmedCode = this.memberCode.trim();
    const trimmedName = this.memberName.trim();
    if (!trimmedCode) {
      alert('Please enter a unique Member Code (e.g. ARF-001).');
      return;
    }
    if (!trimmedName) {
      alert('Please enter a valid member name.');
      return;
    }

    this.submitting = true;
    this.memberService.addMember({
      member_code: trimmedCode,
      name: trimmedName,
      phone: this.phone.trim() || undefined
    }).subscribe({
      next: (created) => {
        this.submitting = false;
        this.showToast(`Member "${created.name}" (${created.member_code}) added successfully.`);
        this.closeForm();
        this.loadMembers();
      },
      error: (err) => {
        this.submitting = false;
        console.error('Failed to save member:', err);
        const detail = err.error?.detail || 'Failed to save member.';
        alert(detail);
      }
    });
  }

  updateMember(): void {
    if (!this.editingMemberId) return;

    const trimmedCode = this.memberCode.trim();
    const trimmedName = this.memberName.trim();
    if (!trimmedCode) {
      alert('Please enter a unique Member Code (e.g. ARF-001).');
      return;
    }
    if (!trimmedName) {
      alert('Please enter a valid member name.');
      return;
    }

    this.submitting = true;
    this.memberService.updateMember(this.editingMemberId, {
      member_code: trimmedCode,
      name: trimmedName,
      phone: this.phone.trim() || undefined
    }).subscribe({
      next: (updated) => {
        this.submitting = false;
        this.showToast(`Member "${updated.name}" (${updated.member_code}) updated successfully.`);
        this.closeForm();
        this.loadMembers();
      },
      error: (err) => {
        this.submitting = false;
        console.error('Failed to update member:', err);
        const detail = err.error?.detail || 'Failed to update member.';
        alert(detail);
      }
    });
  }

  openRemoveModal(member: Member): void {
    this.removingMember = member;
    this.removalReason = '';
    this.showRemoveModal = true;
  }

  closeRemoveModal(): void {
    this.showRemoveModal = false;
    this.removingMember = null;
    this.removalReason = '';
  }

  confirmRemoveMember(): void {
    if (!this.removingMember) return;
    const reason = this.removalReason.trim();
    if (!reason) {
      alert('Please enter a reason for removing this member.');
      return;
    }

    this.submittingRemove = true;
    this.memberService.removeMember(this.removingMember.id, reason).subscribe({
      next: (removed) => {
        this.submittingRemove = false;
        this.showToast(`Member "${removed.name}" marked as Removed. Past contributions remain preserved.`);
        this.closeRemoveModal();
        this.loadMembers();
      },
      error: (err) => {
        this.submittingRemove = false;
        console.error('Failed to remove member:', err);
        alert(err.error?.detail || 'Failed to remove member.');
      }
    });
  }

  reactivateMember(member: Member): void {
    const confirmed = confirm(`Reactivate "${member.name}" with code ${member.member_code || ''} ?`);
    if (!confirmed) return;

    this.memberService.reactivateMember(member.id).subscribe({
      next: (reactivated) => {
        this.showToast(`Member "${reactivated.name}" reactivated successfully.`);
        this.loadMembers();
      },
      error: (err) => {
        console.error('Failed to reactivate member:', err);
        alert(err.error?.detail || 'Failed to reactivate member.');
      }
    });
  }

  private showToast(msg: string): void {
    this.successMessage = msg;
    setTimeout(() => {
      this.successMessage = '';
    }, 4000);
  }
}
