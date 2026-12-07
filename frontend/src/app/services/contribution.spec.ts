import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { ContributionService } from './contribution';

describe('ContributionService', () => {
  let service: ContributionService;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), ContributionService]
    });
    service = TestBed.inject(ContributionService);
  });

  it('should be created', () => {
    expect(service).toBeTruthy();
  });
});
