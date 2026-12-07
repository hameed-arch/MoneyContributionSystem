import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { MemberService } from './member';

describe('MemberService', () => {
  let service: MemberService;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), MemberService]
    });
    service = TestBed.inject(MemberService);
  });

  it('should be created', () => {
    expect(service).toBeTruthy();
  });
});
