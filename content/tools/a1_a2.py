from lib import unit, choose, fill, rewrite, topic

# ---------------- A1 ----------------
unit("A1-T-01","A1","tense",1,"Present Simple: be",
 "Say who you are, your role and your team.",
 "Dùng am / is / are để giới thiệu bản thân, vai trò, trạng thái. I am, you/we/they are, he/she/it is. Phủ định thêm not; câu hỏi đảo be lên trước.",
 ["I am (I'm) + noun / adjective","He / She / It is (He's) …","We / You / They are (We're) …","Question: Are you …? Is it …?"],
 ["I'm a backend developer.","Linh is our tester.","Are you on the mobile team?","The build isn't ready yet."],
 [("I developer.","I'm a developer.","Thiếu động từ be và mạo từ a."),("She are busy.","She is busy.","She đi với is."),("You are tester?","Are you a tester?","Câu hỏi phải đảo be lên đầu.")],
 "Introduce yourself to a new teammate in two sentences.",
 [choose("Linh ___ our QA engineer.",["am","is","are"],"is","Linh = she → is."),
  fill("___ you free for a quick call?","Are","Câu hỏi với you → Are đứng đầu.",["are"]),
  rewrite("Make it a correct sentence.","I backend developer on the payment team.","I'm a backend developer on the payment team.","Cần I'm và mạo từ a.",["I am a backend developer on the payment team."])])

unit("A1-T-02","A1","tense",2,"Present Simple: routines",
 "Describe what you usually do at work.",
 "Dùng cho thói quen, việc lặp lại, sự thật. Ngôi he/she/it thêm -s/-es. Phủ định: don't / doesn't + động từ nguyên mẫu.",
 ["I / You / We / They + verb","He / She / It + verb-s","don't / doesn't + verb","Do / Does … + verb?"],
 ["We have a stand-up at 9:30 every day.","Minh reviews PRs in the afternoon.","The pipeline doesn't run on weekends.","Do you work from home on Fridays?"],
 [("She review PRs every day.","She reviews PRs every day.","Ngôi she cần thêm -s."),("He doesn't works on Mondays.","He doesn't work on Mondays.","Sau doesn't dùng động từ nguyên mẫu."),("We are have stand-up at 9.","We have a stand-up at 9.","Không dùng are với động từ thường.")],
 "Write two sentences about your normal workday.",
 [choose("The tests ___ every night.",["run","runs","running"],"run","The tests là số nhiều → run."),
  fill("Linh ___ (check) the bug list every morning.","checks","Linh = she → checks."),
  rewrite("Fix the sentence.","He don't join the stand-up on Fridays.","He doesn't join the stand-up on Fridays.","He → doesn't, không dùng don't.",["He does not join the stand-up on Fridays.","He doesn't join the stand-up on Friday."])])

unit("A1-T-03","A1","tense",3,"Present Continuous: now",
 "Say what you are doing right now.",
 "Dùng cho việc đang diễn ra lúc nói hoặc giai đoạn hiện tại. Cấu trúc: am/is/are + V-ing.",
 ["am / is / are + verb-ing","am not / isn't / aren't + verb-ing","Are you + verb-ing?"],
 ["I'm fixing the login bug now.","Linh is testing the new build.","We aren't using that library anymore.","Are you working on the API today?"],
 [("I fixing it now.","I'm fixing it now.","Thiếu am."),("I am fix the bug.","I am fixing the bug.","Sau am cần V-ing."),("She is work from home today.","She is working from home today.","is + V-ing.")],
 "Tell your team what you are working on right now.",
 [choose("Wait, I ___ the server now.",["restart","am restarting","restarts"],"am restarting","Việc đang làm lúc nói → am + V-ing."),
  fill("They ___ (deploy) the hotfix at the moment.","are deploying","They → are + deploying.")])

unit("A1-T-04","A1","tense",4,"Past Simple: was / were",
 "Say where you were and how things were.",
 "was dùng với I/he/she/it, were dùng với you/we/they. Dùng cho trạng thái trong quá khứ đã kết thúc.",
 ["I / He / She / It + was","You / We / They + were","wasn't / weren't","Was it …? Were you …?"],
 ["I was in a meeting at 10.","The server was down for ten minutes.","We weren't in the office yesterday.","Were you at the demo?"],
 [("The server were slow yesterday.","The server was slow yesterday.","The server = it → was."),("I am in a meeting yesterday.","I was in a meeting yesterday.","Có yesterday → quá khứ was.")],
 "Explain why you missed a message yesterday.",
 [choose("Sorry, I ___ in a meeting when you called.",["was","were","am"],"was","Việc đã qua (when you called), chủ ngữ I → was."),
  fill("The tests ___ (be) green yesterday.","were","Đã qua, The tests số nhiều → were.")])

unit("A1-T-05","A1","tense",5,"can / can't",
 "Say what you can and can't do, and ask simply.",
 "can + động từ nguyên mẫu để nói khả năng hoặc xin phép/nhờ. Không thêm -s, không dùng to.",
 ["can / can't + verb","Can you + verb?","Can I + verb?"],
 ["I can help after lunch.","I can't access the staging server.","Can you check my PR?","Can I share my screen?"],
 [("I can to help.","I can help.","Sau can không dùng to."),("She cans join.","She can join.","can không thêm -s.")],
 "Ask a teammate for help with one small thing.",
 [choose("___ you send me the link?",["Can","Do","Are"],"Can","Nhờ ai đó: Can you…?"),
  fill("I ___ (can / not) open the file. Can you resend it?","can't","Phủ định của can là can't.",["cannot","can not"])])

unit("A1-PT-01","A1","pattern",1,"I'm a/an + role on the + team",
 "Introduce yourself in one line.",
 "Mẫu giới thiệu ngắn: vai trò + nhóm. Dùng a trước âm phụ âm, an trước âm nguyên âm (tính theo cách đọc, không theo chữ cái): an engineer, an API, nhưng a user, a UI.",
 ["I'm a/an + role (+ on the + team name)"],
 ["I'm a frontend developer on the checkout team.","I'm an engineer on the data team."],
 [("I'm engineer.","I'm an engineer.","Cần mạo từ an trước engineer.")],
 "Introduce yourself in the team channel.",
 [fill("I'm ___ engineer on the mobile team.","an","engineer bắt đầu bằng âm nguyên âm /e/ → an."),
  rewrite("Make it natural.","My position is tester in team payment.","I'm a tester on the payment team.","Dùng I'm a + role + on the … team.",["I am a tester on the payment team.","I'm a tester in the payment team."])],
 audience=["teammate"])

unit("A1-PT-02","A1","pattern",2,"I work on + area",
 "Say what you work on.",
 "work on + phần việc/dự án. Không dùng work about hay work for khi nói về phần việc.",
 ["I work on + product / feature / area"],
 ["I work on the payment API.","She works on the mobile app."],
 [("I work about the API.","I work on the API.","Giới từ đúng là on.")],
 "Write one line about what you work on.",
 [choose("I work ___ the search feature.",["on","about","in"],"on","work on + phần việc.")])

unit("A1-PT-03","A1","pattern",3,"Can you + verb, please?",
 "Ask for simple help politely.",
 "Thêm please ở cuối cho lịch sự. Với teammate đủ dùng; với client nên dùng Could you please (B1).",
 ["Can you + verb + …, please?"],
 ["Can you check this, please?","Can you send me the file, please?"],
 [("You check this.","Can you check this, please?","Câu mệnh lệnh nghe cộc; dùng câu hỏi nhờ.")],
 "Ask a teammate to look at your PR.",
 [rewrite("Make it polite.","Check my PR.","Can you check my PR, please?","Biến mệnh lệnh thành câu nhờ.",["Can you please check my PR?"],"teammate")],
 audience=["teammate"])

unit("A1-PT-04","A1","pattern",4,"Thanks for + noun / V-ing",
 "Say thanks in a natural way.",
 "Thanks for + danh từ hoặc V-ing. Không dùng Thanks for + động từ nguyên mẫu.",
 ["Thanks for + noun","Thanks for + verb-ing"],
 ["Thanks for the review!","Thanks for helping me with the bug."],
 [("Thanks for help me.","Thanks for helping me.","Sau for cần V-ing.")],
 "Thank someone who helped you today.",
 [fill("Thanks for ___ (fix) the test so fast!","fixing","Sau for dùng V-ing.")])

topic("A1","T1","Team and roles",[
 ("developer","noun","lập trình viên","Two developers joined our team.",["frontend developer","backend developer"],"neutral"),
 ("tester","noun","người kiểm thử","The tester found three bugs.",["QA tester"],"neutral"),
 ("manager","noun","quản lý","My manager approved the plan.",["project manager","engineering manager"],"neutral"),
 ("team","noun","nhóm","Our team has six people.",["join the team","team lead"],"neutral"),
 ("meeting","noun","cuộc họp","I have a meeting at 2.",["have a meeting","in a meeting"],"neutral"),
 ("task","noun","việc, đầu việc","I have two tasks today.",["finish a task","assign a task"],"neutral"),
 ("colleague","noun","đồng nghiệp","A colleague helped me.",["a colleague of mine"],"neutral"),
 ("client","noun","khách hàng","The client wants a demo.",["client meeting","client feedback"],"neutral")])
topic("A1","T2","Daily work",[
 ("start","verb","bắt đầu","I start work at 9.",["start work","start a task"],"neutral"),
 ("finish","verb","hoàn thành, xong","I finish at 6.",["finish a task","finish work"],"neutral"),
 ("check","verb","kiểm tra","Can you check this?",["check a PR","check email"],"neutral"),
 ("send","verb","gửi","I'll send the link.",["send an email","send a file"],"neutral"),
 ("fix","verb","sửa (lỗi)","I fixed the bug.",["fix a bug","fix an issue"],"neutral"),
 ("test","verb","kiểm thử","Please test the new build.",["test a feature","test on staging"],"neutral"),
 ("break","noun","giờ nghỉ","Let's take a short break.",["take a break","lunch break"],"casual"),
 ("call","noun","cuộc gọi","Do you have time for a call?",["quick call","join a call"],"neutral")])

# ---------------- A2 ----------------
unit("A2-T-01","A2","tense",1,"Past Simple: regular and irregular",
 "Say what you did yesterday or last week.",
 "Dùng cho việc đã xong tại thời điểm xác định (yesterday, last week, at 3pm). Động từ có quy tắc thêm -ed; bất quy tắc phải học (went, wrote, found). Phủ định/câu hỏi dùng didn't / did + nguyên mẫu.",
 ["verb-ed / irregular past","didn't + verb","Did you + verb?"],
 ["I fixed the bug yesterday.","We found the issue last night.","I didn't merge it on Monday.","Did you deploy it this morning?"],
 [("I fix the bug yesterday.","I fixed the bug yesterday.","Có yesterday → dùng quá khứ."),("Did you deployed it?","Did you deploy it?","Sau did dùng nguyên mẫu."),("We finded the cause.","We found the cause.","find → found (bất quy tắc).")],
 "Write two sentences about what you did yesterday.",
 [choose("We ___ the release last Friday.",["ship","shipped","have shipped"],"shipped","last Friday là mốc đã qua → Past Simple."),
  fill("I ___ (write) the tests yesterday.","wrote","write → wrote."),
  rewrite("Fix the tense.","Yesterday I deploy the new version.","Yesterday I deployed the new version.","Mốc yesterday → deployed.",["I deployed the new version yesterday."])])

unit("A2-T-02","A2","tense",2,"Past Continuous",
 "Say what was happening when something else happened.",
 "was/were + V-ing cho việc đang diễn ra tại một thời điểm trong quá khứ; thường đi với when + Past Simple để kể việc chen ngang.",
 ["was / were + verb-ing","… when + past simple"],
 ["I was testing on staging when the build failed.","We were having lunch when the alert came."],
 [("I tested when the build failed.","I was testing when the build failed.","Việc đang diễn ra bị chen ngang → was testing.")],
 "Describe what you were doing when a problem started.",
 [choose("I ___ the logs when you called.",["was checking","checked","am checking"],"was checking","Đang làm thì bị chen ngang → Past Continuous."),
  fill("They ___ (deploy) when the server went down.","were deploying","They → were + V-ing.")])

unit("A2-T-03","A2","tense",3,"Future: going to and will",
 "Talk about plans and quick decisions.",
 "going to + V cho kế hoạch đã định; will + V cho quyết định ngay lúc nói, lời hứa, dự đoán.",
 ["am/is/are going to + verb (plan)","will + verb (decision now, promise)"],
 ["I'm going to refactor this module next week.","OK, I'll check it now.","I'll send it by 5."],
 [("I will to send it.","I will send it.","Sau will không dùng to."),("Tomorrow I going to test.","Tomorrow I'm going to test.","Thiếu am.")],
 "Tell your lead your plan for tomorrow.",
 [choose("\"The test failed.\" — \"OK, I ___ look now.\"",["will","am going to","look"],"will","Quyết định ngay lúc nói → will."),
  fill("We ___ (release) version 2.1 next Monday. It's planned.","are going to release","Kế hoạch đã định → going to (Present Continuous cũng được vì đã chốt lịch).",["'re going to release","are releasing","'re releasing"])])

unit("A2-T-04","A2","tense",4,"Present Perfect: just, already, yet, ever",
 "Say what you have done, without a finished time.",
 "have/has + V3 cho việc đã xảy ra nhưng không nói rõ khi nào, hoặc vừa xong (just), đã xong sớm (already), chưa (yet). Không dùng với mốc đã qua như yesterday.",
 ["have / has + past participle","just / already (before V3)","… yet (end of question/negative)"],
 ["I've just pushed the fix.","Have you reviewed my PR yet?","She hasn't replied yet.","Have you ever used Terraform?"],
 [("I have fixed it yesterday.","I fixed it yesterday.","Có yesterday → Past Simple."),("Did you review it yet?","Have you reviewed it yet?","yet thường đi với Present Perfect."),("I've already send it.","I've already sent it.","Cần V3: sent.")],
 "Tell your team what you have finished today.",
 [choose("I ___ the doc. Take a look.",["have just updated","just update","updated yesterday"],"have just updated","Vừa xong, không có mốc → have just + V3."),
  fill("Has the client ___ (reply) yet?","replied","Has + V3."),
  rewrite("Fix the tense.","I have merged it last night.","I merged it last night.","last night là mốc đã qua → Past Simple.")])

unit("A2-T-05","A2","tense",5,"have to / should",
 "Say what is necessary and give simple advice.",
 "have to + V: bắt buộc (do quy định). should + V: nên (lời khuyên). Phủ định don't have to = không cần; shouldn't = không nên.",
 ["have / has to + verb","don't have to + verb","should / shouldn't + verb"],
 ["We have to update the dependency this week.","You don't have to join the call.","You should add a test for this case."],
 [("You should to add a test.","You should add a test.","Sau should không dùng to."),("She have to finish it.","She has to finish it.","She → has to.")],
 "Give a teammate one piece of advice about their PR.",
 [choose("You ___ come to the retro. It's optional.",["don't have to","mustn't","have to"],"don't have to","Không bắt buộc → don't have to.")])

unit("A2-PT-01","A2","pattern",1,"I'm going to + verb + time",
 "Share a plan with a clear time.",
 "Thông báo kế hoạch rõ ràng, có mốc thời gian để người khác yên tâm.",
 ["I'm going to + verb + by / on / at + time"],
 ["I'm going to finish the UI by Thursday.","I'm going to start the migration on Monday."],
 [("I will going to finish.","I'm going to finish.","Không dùng will với going to.")],
 "Tell your lead what you plan to finish and when.",
 [fill("I'm going ___ test it this afternoon.","to","going to + V.")],
 audience=["manager","teammate"])

unit("A2-PT-02","A2","pattern",2,"I've just + past participle",
 "Give a quick status: something just finished.",
 "Báo trạng thái nhanh: vừa xong việc gì. Hợp với Slack.",
 ["I've just + past participle (+ object)"],
 ["I've just merged the PR.","I've just sent you the logs."],
 [("I just have sent it.","I've just sent it.","just đứng giữa have và V3.")],
 "Post a one-line status in your team channel.",
 [rewrite("Make it a quick status.","I finish the PR now already.","I've just finished the PR.","Dùng I've just + V3 cho việc vừa xong.",["I have just finished the PR."])],
 audience=["teammate"])

unit("A2-PT-03","A2","pattern",3,"Could you + verb, please?",
 "Ask more politely than Can you.",
 "Could you lịch sự hơn Can you; hợp với manager và người ngoài nhóm.",
 ["Could you + verb + …, please?"],
 ["Could you share the design file, please?","Could you take a look when you have time?"],
 [("Could you to check?","Could you check?","Sau could không dùng to.")],
 "Ask someone outside your team for a file.",
 [rewrite("Make it polite.","Send me the API doc.","Could you send me the API doc, please?","Dùng Could you … please.",["Could you please send me the API doc?"],"manager")],
 audience=["manager","client"])

unit("A2-PT-04","A2","pattern",4,"Sorry, do you mean …?",
 "Check that you understood.",
 "Hỏi lại để chắc chắn, thay vì im lặng hoặc đoán. Rất hữu ích trong họp và chat.",
 ["Sorry, do you mean + noun / clause?","Just to check: …?"],
 ["Sorry, do you mean the staging server?","Just to check: you need it by Friday?"],
 [("What you mean?","Sorry, what do you mean?","Thiếu do và nghe cộc.")],
 "Ask your lead to clarify one unclear request.",
 [fill("Sorry, ___ you mean the old login page?","do","Câu hỏi: do you mean…?")])

unit("A2-PT-05","A2","pattern",5,"Let me + verb",
 "Offer to do something.",
 "Let me + V: tôi sẽ làm (đề nghị, nhận việc). Ngắn, tự nhiên.",
 ["Let me + verb"],
 ["Let me check and get back to you.","Let me try it on my machine."],
 [("Let me to check.","Let me check.","Sau let me không dùng to.")],
 "Reply to a question you can't answer yet.",
 [choose("Let me ___ the logs.",["check","to check","checking"],"check","Let me + V nguyên mẫu.")])

topic("A2","T1","Bugs and testing",[
 ("bug","noun","lỗi phần mềm","I found a bug in the login form.",["find a bug","fix a bug","report a bug"],"neutral"),
 ("error message","noun","thông báo lỗi","The error message says 'timeout'.",["show an error message"],"neutral"),
 ("crash","verb","bị sập, văng app","The app crashes on startup.",["the app crashes"],"neutral"),
 ("steps to reproduce","noun","các bước tái hiện lỗi","Please add steps to reproduce.",["add steps to reproduce"],"neutral"),
 ("screenshot","noun","ảnh chụp màn hình","Can you attach a screenshot?",["take a screenshot","attach a screenshot"],"neutral"),
 ("expected result","noun","kết quả mong đợi","Expected result: the page loads.",["expected vs actual"],"neutral"),
 ("actual result","noun","kết quả thực tế","Actual result: a blank page.",["expected vs actual"],"neutral"),
 ("test case","noun","trường hợp kiểm thử","I added two test cases.",["write a test case"],"neutral")])
topic("A2","T2","Meetings",[
 ("agenda","noun","chương trình họp","I'll share the agenda.",["share the agenda","on the agenda"],"neutral"),
 ("stand-up","noun","họp nhanh hằng ngày","See you at stand-up.",["daily stand-up"],"casual"),
 ("schedule","verb","lên lịch","Let's schedule a call.",["schedule a meeting"],"neutral"),
 ("invite","noun","lời mời (lịch)","I sent you an invite.",["send an invite","calendar invite"],"neutral"),
 ("join","verb","tham gia","I'll join in five minutes.",["join a call","join late"],"neutral"),
 ("notes","noun","ghi chú cuộc họp","Who's taking notes?",["take notes","meeting notes"],"neutral"),
 ("decide","verb","quyết định","We decided to wait.",["decide on","decide to"],"neutral"),
 ("follow up","verb","liên hệ lại, trao đổi tiếp (sau họp/email) để cập nhật hoặc nhắc","I'll follow up by email.",["follow up on","follow up with"],"neutral")])
