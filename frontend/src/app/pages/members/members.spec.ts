import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { Members } from './members';

describe('Members', () => {
  let component: Members;
  let fixture: ComponentFixture<Members>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [Members],
      providers: [provideHttpClient()]
    }).compileComponents();

    fixture = TestBed.createComponent(Members);
    component = fixture.componentInstance;
    await fixture.whenStable();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
