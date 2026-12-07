import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideRouter } from '@angular/router';
import { PaymentRecords } from './payment-records';

describe('PaymentRecords', () => {
  let component: PaymentRecords;
  let fixture: ComponentFixture<PaymentRecords>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [PaymentRecords],
      providers: [provideHttpClient(), provideRouter([])]
    }).compileComponents();

    fixture = TestBed.createComponent(PaymentRecords);
    component = fixture.componentInstance;
    await fixture.whenStable();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
