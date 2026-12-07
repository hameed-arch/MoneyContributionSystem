import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';

export interface Contribution {
  id: number;
  member_id: number;
  member_name: string;
  member_code?: string | null;
  month: string;
  year: number;
  amount: number;
  payment_date: string;
  payment_mode?: string;
  transaction_id?: string;
  created_at?: string;
}

export interface ContributionCreate {
  member_id: number;
  month: string;
  amount: number;
  payment_date: string;
  payment_mode?: string;
  transaction_id?: string;
}

export interface ContributionUpdate {
  member_id?: number;
  month?: string;
  amount?: number;
  payment_date?: string;
  payment_mode?: string;
  transaction_id?: string;
}

export interface DashboardStats {
  total_members: number;
  opening_balance: number;
  total_contributions: number;
  total_other_income: number;
  total_varavu: number;
  total_selavu: number;
  current_balance: number;
  current_month_collection: number;
  current_month_selavu: number;
  carried_forward: number;
  payments_recorded: number;
  current_month_name: string;
}

export interface OtherIncome {
  id: number;
  donor_name: string;
  amount: number;
  date: string;
  month: string;
  year: number;
  notes?: string | null;
  created_at?: string;
}

export interface OtherIncomeCreate {
  donor_name: string;
  amount: number;
  date: string;
  notes?: string;
}

export interface MonthlyStatementRow {
  month: string;
  month_number: number;
  opening_balance: number;
  varavu_contributions: number;
  varavu_other_income: number;
  total_varavu: number;
  total_selavu: number;
  closing_balance: number;
}

export interface YearlyStatementRow {
  year: number;
  opening_balance: number;
  varavu_contributions: number;
  varavu_other_income: number;
  total_varavu: number;
  total_selavu: number;
  closing_balance: number;
}

export interface StatementResponse {
  opening_balance: number;
  selected_year: number;
  available_years: number[];
  monthly_summary: MonthlyStatementRow[];
  yearly_summary: YearlyStatementRow[];
}

@Injectable({
  providedIn: 'root'
})
export class ContributionService {
  private baseUrl = environment.apiBaseUrl;

  constructor(private http: HttpClient) {}

  /**
   * Fetch contributions with optional filters for member and month
   */
  getContributions(memberId?: number, month?: string): Observable<Contribution[]> {
    let params = new HttpParams();
    if (memberId && memberId > 0) {
      params = params.set('member_id', memberId.toString());
    }
    if (month && month !== 'All Months' && month.trim() !== '') {
      params = params.set('month', month);
    }
    return this.http.get<Contribution[]>(`${this.baseUrl}/contributions`, { params });
  }

  /**
   * Fetch a single contribution by ID
   */
  getContribution(id: number): Observable<Contribution> {
    return this.http.get<Contribution>(`${this.baseUrl}/contributions/${id}`);
  }

  /**
   * Record a new monthly contribution
   */
  addContribution(contribution: ContributionCreate): Observable<Contribution> {
    return this.http.post<Contribution>(`${this.baseUrl}/contributions`, contribution);
  }

  /**
   * Update an existing contribution record
   */
  updateContribution(id: number, contribution: ContributionUpdate): Observable<Contribution> {
    return this.http.put<Contribution>(`${this.baseUrl}/contributions/${id}`, contribution);
  }

  /**
   * Delete a contribution record
   */
  deleteContribution(id: number): Observable<{ message: string }> {
    return this.http.delete<{ message: string }>(`${this.baseUrl}/contributions/${id}`);
  }

  /**
   * Fetch aggregate stats for the Dashboard
   */
  getDashboardStats(): Observable<DashboardStats> {
    return this.http.get<DashboardStats>(`${this.baseUrl}/dashboard`);
  }

  getOtherIncomes(month?: string, year?: number): Observable<OtherIncome[]> {
    let params = new HttpParams();
    if (month && month !== 'All Months' && month.trim() !== '') {
      params = params.set('month', month);
    }
    if (year) {
      params = params.set('year', year.toString());
    }
    return this.http.get<OtherIncome[]>(`${this.baseUrl}/other-income`, { params });
  }

  addOtherIncome(data: OtherIncomeCreate): Observable<OtherIncome> {
    return this.http.post<OtherIncome>(`${this.baseUrl}/other-income`, data);
  }

  updateOtherIncome(id: number, data: Partial<OtherIncomeCreate>): Observable<OtherIncome> {
    return this.http.put<OtherIncome>(`${this.baseUrl}/other-income/${id}`, data);
  }

  deleteOtherIncome(id: number): Observable<{ message: string }> {
    return this.http.delete<{ message: string }>(`${this.baseUrl}/other-income/${id}`);
  }

  setOpeningBalance(opening_balance: number): Observable<{ opening_balance: number }> {
    return this.http.put<{ opening_balance: number }>(`${this.baseUrl}/settings/opening-balance`, { opening_balance });
  }

  getStatements(year?: number): Observable<StatementResponse> {
    let params = new HttpParams();
    if (year) {
      params = params.set('year', year.toString());
    }
    return this.http.get<StatementResponse>(`${this.baseUrl}/statements`, { params });
  }

  /**
   * Request Excel report generation from FastAPI backend and trigger browser download
   */
  downloadExcel(): void {
    this.http.get(`${this.baseUrl}/export/excel`, { responseType: 'blob' }).subscribe({
      next: (blob) => {
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        const now = new Date();
        const dateStr = now.toISOString().slice(0, 10);
        a.download = `trust_contributions_${dateStr}.xlsx`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        window.URL.revokeObjectURL(url);
      },
      error: (err) => {
        console.error('Excel download failed:', err);
        alert('Failed to generate Excel file. Please ensure the Python FastAPI backend is running on http://127.0.0.1:8000.');
      }
    });
  }
}
