# One project: ShopSphere E-commerce Platform Development
SEED = {
"employees": [
 (1,"Priya Sharma","Project Manager","Delivery"), (2,"Arjun Reddy","Backend Lead","Platform"),
 (3,"Sneha Iyer","Frontend Developer","Web"), (4,"Rahul Verma","QA Engineer","Quality"),
 (5,"Fatima Khan","UX Designer","Design"), (6,"Kiran Rao","DevOps Engineer","Platform")],
"meetings": [
 (1,"Project Kickoff","2026-11-09","Completed","Scope agreed for ShopSphere: product catalog, cart, checkout and payments. Launch target is 20 January 2027."),
 (2,"Architecture and Payment Design","2026-11-18","Completed","Reviewed service boundaries. Razorpay chosen for payments. Checkout depends on the payment API."),
 (3,"Sprint 1 Review","2026-11-30","Completed","Catalog API demoed. Payment sandbox keys arrived late, so the payment API moves to 14 December."),
 (4,"UX and Checkout Review","2026-12-07","Completed","Checkout redesigned to a single page. Guest checkout added to scope."),
 (5,"Sprint 2 Review","2026-12-14","Completed","Payment API still failing webhook retries, moved to 22 December. Load testing not yet planned in detail."),
 (6,"Release Readiness Sync","2026-12-21","Upcoming","Agenda: payment API status, checkout integration, regression and load test plan.")],
"attendees": [(1,1),(1,2),(1,3),(1,4),(1,5),(1,6),(2,1),(2,2),(2,6),(2,3),(3,1),(3,2),(3,3),(3,4),
 (4,1),(4,5),(4,3),(5,1),(5,2),(5,4),(5,6),(6,1),(6,2),(6,3),(6,4),(6,6)],
"decisions": [
 (1,1,"Launch ShopSphere on 20 January 2027."), (2,2,"Use Razorpay as the payment gateway."),
 (3,2,"Deploy services as containers with a staging environment."), (4,3,"Payment API deadline moved to 14 December."),
 (5,4,"Use single-page checkout with guest checkout."), (6,5,"Payment API deadline moved again to 22 December.")],
"commitments": [
 (1,1,5,"Deliver wireframes for catalog and cart","2026-11-16","2026-11-16","Done",None),
 (2,1,6,"Set up CI/CD and staging environment","2026-11-27","2026-11-27","Done",None),
 (3,2,2,"Build product catalog API","2026-11-28","2026-11-28","Done",None),
 (4,2,2,"Deliver payment API with webhooks","2026-12-22","2026-12-04","In Progress",None),
 (5,2,3,"Build catalog and cart pages","2026-12-10","2026-12-10","Done",3),
 (6,4,5,"Finalize single-page checkout design","2026-12-11","2026-12-11","Done",None),
 (7,4,3,"Integrate checkout with payment API","2026-12-18","2026-12-18","Pending",4),
 (8,3,4,"Write checkout and payment regression tests","2026-12-15","2026-12-15","In Progress",7),
 (9,5,6,"Plan and run load test on staging","2026-12-30","2026-12-30","Pending",7),
 (10,5,1,"Share revised launch plan with stakeholders","2026-12-16","2026-12-16","Pending",4),
 (11,4,1,"Approve guest checkout scope change","2026-12-09","2026-12-09","Done",None)],
"deadline_changes": [
 (1,4,3,"2026-12-04","2026-12-14","Payment sandbox keys arrived late"),
 (2,4,5,"2026-12-14","2026-12-22","Webhook retry failures")],
}
