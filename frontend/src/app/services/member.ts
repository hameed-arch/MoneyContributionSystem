import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';

export interface Member {
  id: number;
  member_code?: string | null;
  name: string;
  phone?: string | null;
  status?: string;
  removal_reason?: string | null;
  removed_at?: string | null;
  created_at?: string;
}

export interface MemberCreate {
  member_code: string;
  name: string;
  phone?: string;
}

export interface MemberUpdate {
  member_code?: string;
  name?: string;
  phone?: string;
}

@Injectable({
  providedIn: 'root'
})
export class MemberService {
  private apiUrl = `${environment.apiBaseUrl}/members`;

  constructor(private http: HttpClient) {}

  /**
   * Fetch registered members from backend REST API
   */
  getMembers(activeOnly: boolean = false): Observable<Member[]> {
    const url = activeOnly ? `${this.apiUrl}?active_only=true` : this.apiUrl;
    return this.http.get<Member[]>(url);
  }

  /**
   * Fetch a single member by ID
   */
  getMember(id: number): Observable<Member> {
    return this.http.get<Member>(`${this.apiUrl}/${id}`);
  }

  /**
   * Create a new member in SQLite database via backend REST API
   */
  addMember(member: MemberCreate): Observable<Member> {
    return this.http.post<Member>(this.apiUrl, member);
  }

  /**
   * Update an existing member record
   */
  updateMember(id: number, member: MemberUpdate): Observable<Member> {
    return this.http.put<Member>(`${this.apiUrl}/${id}`, member);
  }

  /**
   * Soft-remove a member with a reason (preserves member & all payments)
   */
  removeMember(id: number, reason: string): Observable<Member> {
    return this.http.post<Member>(`${this.apiUrl}/${id}/remove`, { reason });
  }

  /**
   * Reactivate a removed member with their original member_code
   */
  reactivateMember(id: number): Observable<Member> {
    return this.http.post<Member>(`${this.apiUrl}/${id}/reactivate`, {});
  }

  /**
   * Delete a member and their contributions from the database
   */
  deleteMember(id: number): Observable<{ message: string }> {
    return this.http.delete<{ message: string }>(`${this.apiUrl}/${id}`);
  }
}
