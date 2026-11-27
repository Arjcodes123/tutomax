## Maneeha (Developer, Frontend Lead)
**Yesterday:** S1-11 fix for Abdul Rehman Javaid's 429 finding (locked code shows the API text, waits of 120 s or more in minutes), the logout test string, `skipForbidden` in the client, and a Chrome review of Qurat ul Ain's attendance UI (approve, three low findings). 63 tests green.
**Today (50%, presentation prep, light day):** (1) Qurat ul Ain's condition for S1-14: run screens 33, 34 and 41 at 360 px in my own fresh tab (127.0.0.1, backend 8014, Vite 5176, private DB) and write one clean line. (2) Set my states from the written sign-offs only. (3) Small frontend findings if any. Javeria's `client.ts` findings stay on the list for Day 9.
**Blockers:** None.
**Replies to the team:**
- to Abdul Rehman Javaid: thanks for being straight that you did not click the shell (S1-09). Qurat ul Ain's Day 7 report says she used the shell in Chrome (login, protected pages, sign out, session expiry) and accepts it as second person, so I will use her written line. Your S1-18 sign-off with the gaps written down is also noted. S1-11 stays In Review until the Day 9 click-through.
- to Qurat ul Ain: you asked for one line on S1-14, it comes today from my own tab. About my Day 7 note on your "Session expired" tab: a cookie is shared by host and not by port, so two runs on the same host can overwrite each other. I use 127.0.0.1 and you use localhost, but someone else may be on 127.0.0.1 too.
- to Javeria: your `client.ts` findings are not forgotten, they are planned for Day 9 (code freeze is end of that day, so I will keep them small).
