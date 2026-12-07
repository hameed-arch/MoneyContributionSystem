import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';

export interface Selavu {
  id: number;
  date: string;
  month: string;
  year: number;
  recipient_name: string;
  phone?: string | null;
  reason: 'medical' | 'education' | 'emergency' | 'other' | string;
  amount: number;
  payment_mode?: string;
  reference_number?: string | null;
  notes?: string | null;
  created_at?: string;
}

export interface SelavuCreate {
  date: string;
  recipient_name: string;
  phone?: string;
  reason: string;
  amount: number;
  payment_mode?: string;
  reference_number?: string;
  notes?: string;
}

export interface SelavuUpdate {
  date?: string;
  recipient_name?: string;
  phone?: string;
  reason?: string;
  amount?: number;
  payment_mode?: string;
  reference_number?: string;
  notes?: string;
}

export interface SelavuSummary {
  total_selavu: number;
  current_month_selavu: number;
  current_month_name: string;
  available_balance: number;
  records_count: number;
}

@Injectable({
  providedIn: 'root'
})
export class SelavuService {
  private baseUrl = `${environment.apiBaseUrl}/selavu`;

  constructor(private http: HttpClient) {}

  getSelavuList(month?: string, year?: number): Observable<Selavu[]> {
    let params = new HttpParams();
    if (month && month !== 'All Months' && month.trim() !== '') {
      params = params.set('month', month);
    }
    if (year) {
      params = params.set('year', year.toString());
    }
    return this.http.get<Selavu[]>(this.baseUrl, { params });
  }

  getSummary(): Observable<SelavuSummary> {
    return this.http.get<SelavuSummary>(`${this.baseUrl}/summary`);
  }

  addSelavu(data: SelavuCreate): Observable<Selavu> {
    return this.http.post<Selavu>(this.baseUrl, data);
  }

  updateSelavu(id: number, data: SelavuUpdate): Observable<Selavu> {
    return this.http.put<Selavu>(`${this.baseUrl}/${id}`, data);
  }

  deleteSelavu(id: number): Observable<{ message: string }> {
    return this.http.delete<{ message: string }>(`${this.baseUrl}/${id}`);
  }
}
