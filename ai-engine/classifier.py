"""
Forensic Evidence Classifier
=============================
TF-IDF + Logistic Regression pipeline for classifying digital forensic evidence
into predefined cybercrime categories.

Categories:
    - financial_fraud
    - phishing
    - identity_theft
    - unauthorized_access
    - general_document
"""

import os
import random
import pickle
import warnings
from typing import List, Tuple, Dict, Optional

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.model_selection import cross_val_score, StratifiedKFold
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    accuracy_score,
    f1_score,
)

warnings.filterwarnings("ignore")

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

CATEGORIES = [
    "financial_fraud",
    "phishing",
    "identity_theft",
    "unauthorized_access",
    "general_document",
]

# ---------------------------------------------------------------------------
# Synthetic training-data generation
# ---------------------------------------------------------------------------

_FIRST_NAMES = [
    "James", "Maria", "Robert", "Linda", "Michael", "Patricia", "David",
    "Jennifer", "William", "Elizabeth", "Richard", "Susan", "Joseph", "Karen",
    "Thomas", "Nancy", "Charles", "Lisa", "Daniel", "Margaret",
]

_LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller",
    "Davis", "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez",
    "Wilson", "Anderson", "Thomas", "Taylor", "Moore", "Jackson", "Martin",
]

_BANKS = [
    "First National Bank", "Global Trust Bank", "Pacific Savings",
    "Metro Credit Union", "Atlantic Federal", "Summit Financial",
    "Heritage Bank", "Coastal Savings", "Liberty Trust", "Union Federal",
]

_COMPANIES = [
    "Acme Corp", "Globex Inc", "Initech", "Umbrella LLC", "Stark Industries",
    "Wayne Enterprises", "Oscorp", "Cyberdyne Systems", "Soylent Corp",
    "Tyrell Corporation", "Weyland-Yutani", "Aperture Science",
]

_DOMAINS = [
    "secure-login.com", "account-verify.net", "banking-update.org",
    "paypal-security.info", "auth-confirm.com", "identity-check.net",
    "support-ticket.org", "verify-now.info", "secure-auth.com",
    "account-alert.net",
]


def _rand_name() -> str:
    return f"{random.choice(_FIRST_NAMES)} {random.choice(_LAST_NAMES)}"


def _rand_ip() -> str:
    return f"{random.randint(1,254)}.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(1,254)}"


def _rand_amount() -> str:
    return f"${random.randint(100, 999_999):,.2f}"


def _rand_account() -> str:
    return f"{''.join(str(random.randint(0,9)) for _ in range(10))}"


def _rand_date() -> str:
    y = random.randint(2021, 2024)
    m = random.randint(1, 12)
    d = random.randint(1, 28)
    return f"{y}-{m:02d}-{d:02d}"


def _rand_port() -> int:
    return random.choice([22, 23, 80, 443, 3306, 3389, 5432, 5900, 8080, 8443])


# ---- Financial-fraud templates ----

_FRAUD_TEMPLATES = [
    "Suspicious wire transfer of {amt} from account {acct} to offshore account at {bank} on {date}. Transaction flagged by automated fraud detection system.",
    "Unauthorized transaction from account {acct} at {bank}: {amt} transferred to unknown beneficiary {name} without customer approval on {date}.",
    "Fraudulent credit card activity detected on card ending in {card4}. Multiple purchases totaling {amt} at luxury retailers across three states within two hours.",
    "Investigation report: Account holder {name} reported unauthorized withdrawal of {amt} from {bank} savings account. ATM security footage under review.",
    "Alert: Duplicate invoice submission detected. {company} submitted invoice #{inv} for {amt} to both accounts payable and procurement departments.",
    "Money laundering suspicion: Multiple structured deposits of {amt} each into account {acct} at {bank} by {name}, all just below reporting threshold.",
    "Forensic analysis of financial records reveals {name} diverted {amt} from {company} payroll system over the past 18 months through ghost employee scheme.",
    "Tax fraud evidence: {name} filed returns claiming {amt} in fabricated charitable deductions to organizations that do not exist.",
    "Securities fraud alert: Insider trading suspected. {name} purchased {shares} shares of {company} stock 48 hours before unannounced merger on {date}.",
    "Expense report fraud: Employee {name} at {company} submitted {count} duplicate reimbursement claims totaling {amt} between {date} and {date2}.",
    "Ponzi scheme investigation: {name} collected {amt} from {count} investors promising guaranteed {pct}% returns through fictitious {company} investment fund.",
    "Embezzlement case: Chief financial officer {name} systematically transferred {amt} from {company} operating account {acct} to personal holdings.",
    "Check fraud detected: {count} counterfeit checks drawn on {bank} account {acct}, each for approximately {amt}, presented across multiple branches.",
    "Wire fraud scheme: {name} impersonated {company} CEO via email, instructing treasury to wire {amt} to fraudulent account at {bank}.",
    "Credit application fraud: {name} used fabricated employment records at {company} and inflated income to obtain {amt} credit line from {bank}.",
    "Cryptocurrency fraud: {name} operated unlicensed exchange, converting {amt} in stolen funds through multiple wallets to obscure transaction trail.",
    "Insurance fraud: {name} filed {count} false claims with {company} totaling {amt} for property damage that investigation determined never occurred.",
    "Procurement fraud: {name} established shell company to submit inflated bids to {company}, overcharging {amt} on {count} government contracts.",
    "Bank fraud investigation: {name} opened {count} accounts at {bank} using stolen identities, depositing fraudulent checks totaling {amt}.",
    "Accounting fraud: {company} CFO {name} manipulated quarterly earnings reports, overstating revenue by {amt} to inflate stock price.",
    "Vendor kickback scheme: {name} received {amt} in undisclosed payments from {company} in exchange for preferential contract awards.",
    "Payroll fraud: {name} created {count} fictitious employees in {company} HR system, diverting {amt} monthly to personal accounts.",
    "Real estate fraud: {name} submitted forged appraisals inflating property values by {amt} to secure oversized mortgages from {bank}.",
    "Bribery investigation: {name} paid {amt} to government official to secure {company} regulatory approval on {date}.",
    "Trade-based money laundering: {name} used {company} to issue {count} falsified invoices, moving {amt} across borders without detection.",
    "Skimming operation: Modified POS terminal at {company} captured {count} credit card numbers; estimated losses of {amt}.",
    "Loan fraud: {name} submitted falsified financial statements to {bank} to obtain business loan of {amt} for non-existent {company}.",
    "Corporate espionage with financial motive: {name} sold {company} trade secrets for {amt} to competitor on {date}.",
    "Pension fund fraud: Administrator {name} diverted {amt} from {company} employee retirement fund into personal investment accounts.",
    "Gift card fraud ring: {name} orchestrated scheme purchasing {count} gift cards with stolen credit cards, laundering {amt} through resale platforms.",
    "Foreclosure rescue fraud: {name} charged {count} distressed homeowners {amt} each for mortgage modification services never rendered.",
    "Invoice factoring fraud: {name} sold {amt} in fictitious receivables from {company} to multiple factoring companies simultaneously.",
]

_PHISHING_TEMPLATES = [
    "Urgent action required for your account at {bank}. Your account has been temporarily suspended due to suspicious activity. Click here to verify your identity: https://{domain}/verify",
    "Click this link to verify your {bank} account credentials immediately: https://{domain}/auth?token={token}. Failure to act within 24 hours will result in permanent account closure.",
    "Dear customer, we detected unauthorized access to your {bank} account from IP {ip}. Reset your password now at https://{domain}/reset to secure your account.",
    "Your {company} email password expires today. Update your credentials at https://{domain}/update to maintain access. This is an automated security notice.",
    "IMPORTANT: Your tax refund of {amt} is pending. Verify your identity at https://{domain}/irs-verify to receive your refund within 3 business days.",
    "Security alert from {bank}: Your debit card ending in {card4} has been compromised. Confirm your details at https://{domain}/confirm to receive a replacement.",
    "{company} IT Department: We are migrating to a new email system. Enter your current credentials at https://{domain}/migrate to complete the transition by {date}.",
    "You have received a secure document from {name} via {company}. View it at https://{domain}/doc/{token}. Enter your email password to decrypt.",
    "Congratulations! You have been selected for a {company} customer loyalty reward of {amt}. Claim now at https://{domain}/reward before {date}.",
    "Notice: Your {bank} online banking session detected unusual login from {ip}. If this was not you, secure your account at https://{domain}/alert.",
    "Invoice #{inv} from {company} is attached. Due amount: {amt}. If you cannot view the attachment, download it from https://{domain}/invoice/{inv}.",
    "Your {company} subscription will be cancelled unless you update payment at https://{domain}/billing. Current card ending in {card4} was declined.",
    "HR Department: Your direct deposit information needs verification for payroll processing. Update at https://{domain}/hr/payroll by {date}.",
    "Dear {name}, your {bank} account statement is ready. Review it at https://{domain}/statement. Enter your credentials to download the PDF.",
    "Package delivery failed: Your shipment from {company} could not be delivered. Reschedule at https://{domain}/delivery?track={token}. Provide payment for redelivery fee.",
    "Voicemail notification: You have {count} unread voicemails from {name}. Listen at https://{domain}/voicemail. Sign in with your corporate credentials.",
    "Microsoft 365 alert: Unusual sign-in activity from {ip} on your account. Review activity at https://{domain}/ms365-review. Verify your identity now.",
    "Your {bank} wire transfer of {amt} to {name} requires additional verification. Approve at https://{domain}/wire-confirm or the transfer will be cancelled.",
    "IT Security: Mandatory password change required by {date} per company policy. Update at https://{domain}/password-policy. Current password needed for verification.",
    "Shared document from {name}: '{company} Q4 Financial Report.xlsx' awaits your review at https://{domain}/share/{token}. Office 365 login required.",
    "Zoom meeting recording from {name} is available. Watch at https://{domain}/zoom/{token}. Enter your corporate email and password to access.",
    "Your {company} two-factor authentication needs to be re-verified. Complete setup at https://{domain}/2fa-setup by {date} to avoid account lockout.",
    "Apple ID alert: Your account was used to sign in on a new device from {ip}. If this wasn't you, verify at https://{domain}/apple-verify.",
    "{bank} fraud prevention: We blocked a purchase of {amt} at {company}. If this was legitimate, confirm at https://{domain}/unblock.",
    "DocuSign: {name} has sent you a document to sign. Review and sign at https://{domain}/docusign/{token}. Authentication required.",
    "LinkedIn notification: {name} wants to connect. View profile and accept at https://{domain}/linkedin/{token}. Enter your LinkedIn password.",
    "Google Drive: {name} shared 'Confidential Report.pdf' with you. Access at https://{domain}/drive/{token}. Google account verification needed.",
    "Your {company} VPN certificate expires on {date}. Renew at https://{domain}/vpn-renew. Enter your network credentials to generate new certificate.",
    "Account recovery: We received a request to reset your {bank} password from IP {ip}. If this was you, continue at https://{domain}/recover.",
    "PayPal: Your account has been limited. We noticed unusual activity from {ip}. Restore access at https://{domain}/paypal-restore by verifying your information.",
    "{company} benefits enrollment: Open enrollment deadline {date}. Update elections at https://{domain}/benefits. HR credentials required for access.",
    "Dropbox: {name} shared a folder with you. View contents at https://{domain}/dropbox/{token}. Sign in to sync files to your device.",
]

_IDENTITY_TEMPLATES = [
    "Stolen personal information detected: {name}'s Social Security number {ssn}, date of birth, and address were found listed on dark web marketplace.",
    "Fraudulent identity documents discovered: Counterfeit driver's license and passport bearing {name}'s photograph but with altered personal details seized during traffic stop.",
    "Identity theft report: {name} discovered {count} unauthorized credit accounts opened using their personal information at {bank} and {count2} other institutions.",
    "Synthetic identity fraud: Investigators found {count} fabricated identities combining real SSNs of minors with fictitious names, used to open accounts at {bank}.",
    "Medical identity theft: {name}'s health insurance credentials used to obtain {amt} in fraudulent medical services at {count} different healthcare facilities.",
    "Criminal identity theft: {name} arrested for outstanding warrants actually belonging to identity theft suspect who used {name}'s stolen identification during prior arrest.",
    "Tax identity theft: IRS rejected {name}'s tax return because a fraudulent return claiming {amt} refund was already filed using their SSN {ssn}.",
    "Data breach notification: {company} database compromised exposing {count} customer records including names, SSNs, and financial information on {date}.",
    "Account takeover: {name}'s {bank} online banking account accessed from IP {ip} after credentials obtained through data breach at {company}.",
    "Child identity theft: Investigation revealed {name}'s minor child's SSN used to establish credit history and obtain {amt} in loans over {count} years.",
    "Deceased identity exploitation: {count} credit applications submitted using personal information of deceased individuals, obtained from compromised {company} records.",
    "Immigration fraud: Seized documents include {count} counterfeit work authorization cards and Social Security cards bearing names linked to {name}'s identity ring.",
    "Utility fraud: {count} utility accounts in {name}'s name opened at addresses across three states without their knowledge, accumulating {amt} in unpaid balances.",
    "Employment identity fraud: {name} discovered {count} W-2 forms filed under their SSN {ssn} by employers they never worked for, indicating identity misuse.",
    "Driver's license fraud ring: DMV investigation revealed {count} fraudulently obtained licenses using stolen identities, including {name}'s personal information.",
    "Credential stuffing attack: {count} customer accounts at {company} compromised using credentials from previous {bank} data breach, affecting users including {name}.",
    "Dark web monitoring alert: {name}'s complete identity profile including SSN {ssn}, DOB, mother's maiden name, and {bank} account details listed for sale.",
    "Mail theft identity fraud: Postal inspector recovered {count} stolen mail items containing bank statements, tax documents, and pre-approved credit offers addressed to {name}.",
    "Biometric identity fraud: Investigators found deepfake video and voice samples of {name} used to bypass {bank} biometric authentication on {date}.",
    "Healthcare identity fraud: {count} prescriptions filled using {name}'s insurance information at pharmacies in states where the victim has never resided.",
    "Rental application fraud: {name}'s identity used to secure {count} apartment leases with fabricated employment verification from {company}.",
    "Social media impersonation: Fraudulent profiles created using {name}'s photos and personal details across {count} platforms, used to solicit money from contacts.",
    "SIM swapping attack: {name}'s mobile number ported without authorization, enabling access to two-factor authentication codes for {bank} and {count} other accounts.",
    "New account fraud: {count} checking accounts opened in {name}'s name at {bank} branches across {count2} cities; accounts used to deposit and withdraw fraudulent checks.",
    "Benefit fraud: Unemployment benefits totaling {amt} claimed using {name}'s identity in {count} states simultaneously during {date} to {date2}.",
    "Passport fraud investigation: Customs seized {count} fraudulently obtained passports at border checkpoint, {count2} linked to stolen identities from {company} breach.",
    "Credit repair fraud: {name} paid {amt} to fraudulent credit repair company that used stolen identities to dispute legitimate debts on their behalf.",
    "Phishing-enabled identity theft: {name} entered credentials on fake {bank} site at {domain}; within 48 hours, {count} new accounts opened using captured information.",
    "Elderly identity exploitation: Caregiver used {name}'s personal information to open {count} credit cards and obtain {amt} in unauthorized loans from {bank}.",
    "Student loan identity fraud: {count} federal student loan applications filed using {name}'s SSN {ssn}, totaling {amt} in disbursements to fraudulent institutions.",
    "Insurance identity theft: {name}'s auto insurance policy cloned; fraudulent claims totaling {amt} filed against the duplicate policy at {company}.",
    "Voter registration fraud: {count} duplicate voter registrations created using stolen identity information from {company} data breach, detected during audit on {date}.",
]

_ACCESS_TEMPLATES = [
    "Brute force login attempt detected: {count} failed SSH login attempts from IP {ip} targeting server {server} on port {port} within {mins} minutes.",
    "Unauthorized SSH connection established from IP {ip} to production database server {server}. Connection used compromised credentials of user {user}.",
    "Privilege escalation detected: User {user} exploited CVE-2024-{cve} to gain root access on server {server} from IP {ip} on {date}.",
    "Unauthorized VPN connection from IP {ip} using revoked credentials of former employee {name}. Access to internal network resources detected on {date}.",
    "SQL injection attack detected: Malicious queries from IP {ip} targeting {company} web application at {domain}. Database {db} potentially compromised.",
    "Network intrusion detected: Advanced persistent threat actor gained access to {company} network through compromised {server} from IP {ip}.",
    "Unauthorized data exfiltration: {amt_data} of sensitive files transferred from {server} to external IP {ip} via encrypted tunnel on {date}.",
    "Malware detected on workstation {server}: Keylogger capturing credentials sent to command-and-control server at IP {ip} since {date}.",
    "Unauthorized API access: {count} requests to {company} internal API from IP {ip} using stolen API key. Endpoints /users and /financial-records accessed.",
    "Firewall breach: Unauthorized inbound connection from IP {ip} bypassed {company} firewall rules on port {port}, accessing {server}.",
    "Insider threat: User {user} accessed {count} restricted files outside their authorization scope on {server} between {date} and {date2}.",
    "Ransomware deployment: Encryption process initiated on {server} at {company} from compromised account {user}. {count} files encrypted before containment.",
    "Unauthorized cloud access: AWS console login from IP {ip} using {name}'s credentials. {count} EC2 instances launched in unauthorized region.",
    "Lateral movement detected: After initial compromise of {server}, attacker pivoted to {count} additional systems using pass-the-hash technique from IP {ip}.",
    "Wireless network intrusion: Unauthorized device with MAC {mac} associated with {company} corporate WiFi, performing ARP spoofing attacks on {date}.",
    "Remote desktop brute force: {count} failed RDP login attempts on {server} port {port} from IP {ip}. Account {user} locked after threshold exceeded.",
    "Zero-day exploit: Unknown vulnerability in {company} custom application exploited by IP {ip} to execute arbitrary code on {server} on {date}.",
    "DNS tunneling detected: Covert data channel established through DNS queries to {domain} from {server}, exfiltrating data at {rate} per hour.",
    "Container escape: Kubernetes pod on {server} exploited to gain access to host system. Attacker from IP {ip} accessed {count} other containers.",
    "Supply chain attack: Compromised {company} software update server distributed malware to {count} client systems beginning {date}.",
    "Session hijacking: User {user}'s authenticated web session on {domain} intercepted from IP {ip}. Attacker performed {count} unauthorized transactions.",
    "Physical security breach: Unauthorized USB device connected to {server} in {company} data center at {time} on {date}. Device contained exploitation toolkit.",
    "LDAP injection attack: Malicious LDAP queries from IP {ip} extracted {count} user records from {company} Active Directory on {server}.",
    "Man-in-the-middle attack: TLS certificate spoofing detected between {server} and client systems at {company}. Attacker IP: {ip}.",
    "Credential dumping: Mimikatz tool executed on {server}, extracting {count} password hashes from memory. Activity traced to user {user}.",
    "Database privilege abuse: DBA {user} executed unauthorized export of {count} records from {db} database on {server} to personal storage on {date}.",
    "IoT device compromise: {count} IoT devices on {company} network infected via default credentials, participating in DDoS botnet from {date}.",
    "Cloud storage misconfiguration: {company} S3 bucket {server} publicly accessible, exposing {count} sensitive documents. Accessed {count2} times from IP {ip}.",
    "Watering hole attack: {company} frequently visited website {domain} compromised to serve exploit kit targeting employees visiting from {ip} range.",
    "Phishing-based initial access: User {user} clicked malicious link in email, downloading trojan to workstation {server}. Beacon to C2 at IP {ip} detected.",
    "Network scanning: Nmap scan from internal IP {ip} enumerated {count} hosts and {count2} open services on {company} network on {date}.",
    "Unauthorized firmware modification: {server} baseboard management controller firmware altered from IP {ip}, potentially establishing persistent backdoor.",
]

_GENERAL_TEMPLATES = [
    "Quarterly financial report for {company} fiscal year {year}. Revenue: {amt}, operating expenses: {amt2}. Report prepared by {name}.",
    "Meeting minutes from {company} board of directors meeting on {date}. Attendees: {name}, {name2}, {name3}. Topics: budget review, strategic planning.",
    "Annual security audit report for {company}. Assessment period: {date} to {date2}. {count} vulnerabilities identified, {count2} critical findings resolved.",
    "Employee handbook revision for {company}, effective {date}. Updates to sections on remote work policy, data handling procedures, and incident response.",
    "Project status report for {company} digital transformation initiative. Phase {phase} completion: {pct}%. Budget utilized: {amt} of {amt2} allocated.",
    "Internal memorandum from {name}, {title} at {company}. Subject: Updated data retention policy effective {date}. All departments to comply by {date2}.",
    "Training completion report: {count} employees at {company} completed mandatory cybersecurity awareness training for fiscal year {year}.",
    "Vendor assessment report for {company} third-party risk management. Vendor: {company2}. Risk rating: {rating}. Assessment date: {date}.",
    "Network infrastructure documentation for {company}. {count} servers, {count2} workstations, {count3} network devices. Last updated: {date}.",
    "Business continuity plan for {company}. Recovery time objective: {count} hours. Recovery point objective: {count2} hours. Last tested: {date}.",
    "Compliance certification report: {company} achieved {cert} compliance on {date}. Audit conducted by {company2}. Valid through {date2}.",
    "Software license inventory for {company}. {count} active licenses across {count2} vendors. Total annual cost: {amt}. Renewal dates reviewed.",
    "Data classification report for {company}. {count} documents classified: {count2} confidential, {count3} internal, remainder public. Completed {date}.",
    "Incident response plan review for {company}. Last incident: {date}. Response time: {count} minutes. {count2} recommendations for improvement.",
    "Change management log for {company} IT systems. {count} changes approved, {count2} implemented, {count3} rolled back during period {date} to {date2}.",
    "Physical security assessment for {company} headquarters. {count} access control points evaluated. {count2} cameras operational. Report date: {date}.",
    "Asset inventory report for {company} IT department. Total assets: {count}. New acquisitions: {count2}. Decommissioned: {count3}. Valued at {amt}.",
    "Service level agreement review between {company} and {company2}. Uptime achieved: {pct}%. SLA target: {pct2}%. Review period: {date} to {date2}.",
    "Disaster recovery test results for {company}. Test date: {date}. Systems recovered: {count} of {count2}. Total recovery time: {count3} minutes.",
    "Policy review summary for {company} information security program. {count} policies reviewed, {count2} updated, {count3} new policies drafted on {date}.",
    "Budget proposal for {company} IT department fiscal year {year}. Requested: {amt}. Capital expenditure: {amt2}. Operational expenditure: {amt3}.",
    "Risk assessment report for {company}. {count} risks identified, {count2} high priority, {count3} medium priority. Assessment conducted by {name}.",
    "Penetration test report for {company} external network. Test date: {date}. Tester: {name} from {company2}. {count} vulnerabilities found.",
    "Access control review for {company}. {count} user accounts audited. {count2} accounts with excessive privileges identified. Remediation deadline: {date}.",
    "System patching report for {company}. {count} systems scanned, {count2} patches applied, {count3} systems pending reboot. Scan date: {date}.",
    "Email security report for {company}. {count} phishing emails blocked, {count2} malware attachments quarantined, {count3} suspicious URLs filtered in {month}.",
    "Cloud migration status for {company}. {count} of {count2} applications migrated. Cost savings: {amt} annually. Target completion: {date}.",
    "Backup verification report for {company}. {count} backup jobs executed, {count2} successful, {count3} failed. Data verified: {amt_data}. Date: {date}.",
    "Encryption status report for {company}. {count} endpoints encrypted, {count2} servers with disk encryption, {count3} databases with TDE enabled.",
    "User activity report for {company} systems. Period: {date} to {date2}. Active users: {count}. Average daily logins: {count2}. Failed logins: {count3}.",
    "Regulatory compliance update for {company}. New requirements effective {date}. Impact assessment complete. {count} action items identified by {name}.",
    "Software development lifecycle report for {company}. {count} applications in production, {count2} in development, {count3} scheduled for retirement.",
]


def _fill_fraud(template: str) -> str:
    """Fill a financial fraud template with random realistic values."""
    return template.format(
        amt=_rand_amount(),
        acct=_rand_account(),
        bank=random.choice(_BANKS),
        date=_rand_date(),
        name=_rand_name(),
        company=random.choice(_COMPANIES),
        card4=f"{random.randint(1000,9999)}",
        inv=f"{random.randint(10000,99999)}",
        shares=f"{random.randint(100,50000):,}",
        pct=random.randint(12, 45),
        count=random.randint(3, 50),
        date2=_rand_date(),
        ip=_rand_ip(),
        token="".join(random.choices("abcdef0123456789", k=16)),
    )


def _fill_phishing(template: str) -> str:
    """Fill a phishing template with random realistic values."""
    return template.format(
        bank=random.choice(_BANKS),
        domain=random.choice(_DOMAINS),
        token="".join(random.choices("abcdef0123456789", k=16)),
        ip=_rand_ip(),
        company=random.choice(_COMPANIES),
        amt=_rand_amount(),
        name=_rand_name(),
        card4=f"{random.randint(1000,9999)}",
        date=_rand_date(),
        inv=f"{random.randint(10000,99999)}",
        count=random.randint(2, 15),
    )


def _fill_identity(template: str) -> str:
    """Fill an identity theft template with random realistic values."""
    return template.format(
        name=_rand_name(),
        ssn=f"{random.randint(100,999)}-{random.randint(10,99)}-{random.randint(1000,9999)}",
        count=random.randint(2, 30),
        count2=random.randint(2, 10),
        bank=random.choice(_BANKS),
        amt=_rand_amount(),
        company=random.choice(_COMPANIES),
        domain=random.choice(_DOMAINS),
        ip=_rand_ip(),
        date=_rand_date(),
        date2=_rand_date(),
    )


def _fill_access(template: str) -> str:
    """Fill an unauthorized access template with random realistic values."""
    return template.format(
        count=random.randint(5, 10000),
        count2=random.randint(2, 500),
        count3=random.randint(1, 50),
        ip=_rand_ip(),
        server=f"srv-{random.choice(['prod','dev','staging','db','web','app','mail'])}-{random.randint(1,50):02d}",
        port=_rand_port(),
        mins=random.randint(1, 60),
        user=random.choice(["admin", "root", "jsmith", "deploy", "dbadmin", "svc_account", "backup_user"]),
        name=_rand_name(),
        company=random.choice(_COMPANIES),
        domain=random.choice(_DOMAINS),
        db=random.choice(["customers_db", "financial_records", "hr_database", "product_catalog"]),
        date=_rand_date(),
        date2=_rand_date(),
        cve=f"{random.randint(1000,9999)}",
        amt_data=f"{random.randint(1,500)} {'GB' if random.random()>0.5 else 'MB'}",
        mac=":".join(f"{random.randint(0,255):02x}" for _ in range(6)),
        rate=f"{random.randint(1,100)} {'MB' if random.random()>0.5 else 'KB'}",
        time=f"{random.randint(0,23):02d}:{random.randint(0,59):02d}",
    )


def _fill_general(template: str) -> str:
    """Fill a general document template with random realistic values."""
    return template.format(
        company=random.choice(_COMPANIES),
        company2=random.choice(_COMPANIES),
        year=random.randint(2021, 2024),
        amt=_rand_amount(),
        amt2=_rand_amount(),
        amt3=_rand_amount(),
        amt_data=f"{random.randint(1,500)} {'TB' if random.random()>0.5 else 'GB'}",
        name=_rand_name(),
        name2=_rand_name(),
        name3=_rand_name(),
        date=_rand_date(),
        date2=_rand_date(),
        count=random.randint(5, 500),
        count2=random.randint(5, 200),
        count3=random.randint(1, 50),
        phase=random.randint(1, 4),
        pct=random.randint(60, 99),
        pct2=random.randint(95, 100),
        title=random.choice(["CTO", "CISO", "VP Engineering", "Director of IT", "Security Manager"]),
        rating=random.choice(["Low", "Medium", "High", "Critical"]),
        cert=random.choice(["SOC 2 Type II", "ISO 27001", "PCI DSS", "HIPAA", "GDPR"]),
        month=random.choice(["January", "February", "March", "April", "May", "June",
                             "July", "August", "September", "October", "November", "December"]),
    )


def generate_training_data(n_per_class: int = 100) -> Tuple[List[str], List[str]]:
    """
    Generate synthetic training data for the forensic evidence classifier.

    Each category has 30+ unique template variations. Templates are filled with
    randomised realistic values (names, amounts, dates, IPs, etc.) and then
    sampled to produce ``n_per_class`` examples per category.

    Parameters
    ----------
    n_per_class : int
        Number of examples to generate per category.

    Returns
    -------
    texts : list[str]
        Generated document texts.
    labels : list[str]
        Corresponding category labels.
    """
    texts: List[str] = []
    labels: List[str] = []

    config = [
        ("financial_fraud", _FRAUD_TEMPLATES, _fill_fraud),
        ("phishing", _PHISHING_TEMPLATES, _fill_phishing),
        ("identity_theft", _IDENTITY_TEMPLATES, _fill_identity),
        ("unauthorized_access", _ACCESS_TEMPLATES, _fill_access),
        ("general_document", _GENERAL_TEMPLATES, _fill_general),
    ]

    for category, templates, filler in config:
        for _ in range(n_per_class):
            tpl = random.choice(templates)
            texts.append(filler(tpl))
            labels.append(category)

    return texts, labels


# ---------------------------------------------------------------------------
# Classifier
# ---------------------------------------------------------------------------


class ForensicClassifier:
    """
    Evidence classifier using a TF-IDF + Logistic Regression pipeline.

    Classifies digital forensic evidence text into one of five categories:
    ``financial_fraud``, ``phishing``, ``identity_theft``,
    ``unauthorized_access``, ``general_document``.
    """

    CATEGORIES = CATEGORIES

    def __init__(self):
        self.pipeline: Optional[Pipeline] = None
        self._is_trained = False

    # ----- training --------------------------------------------------------

    def train(self, texts: List[str], labels: List[str], cv_folds: int = 5) -> Dict:
        """
        Train the classifier with cross-validation and print metrics.

        Parameters
        ----------
        texts : list[str]
            Training documents.
        labels : list[str]
            Corresponding labels.
        cv_folds : int
            Number of cross-validation folds (default 5).

        Returns
        -------
        dict
            Cross-validation results with mean and std accuracy.
        """
        self.pipeline = Pipeline([
            ("tfidf", TfidfVectorizer(
                max_features=10_000,
                ngram_range=(1, 2),
                min_df=2,
                max_df=0.95,
                sublinear_tf=True,
            )),
            ("clf", LogisticRegression(
                max_iter=1000,
                C=1.0,
                class_weight="balanced",
                solver="lbfgs",
                random_state=42,
            )),
        ])

        # Cross-validation
        skf = StratifiedKFold(n_splits=cv_folds, shuffle=True, random_state=42)
        cv_scores = cross_val_score(
            self.pipeline, texts, labels, cv=skf, scoring="accuracy"
        )

        print(f"Cross-Validation Accuracy ({cv_folds}-fold):")
        print(f"  Mean: {cv_scores.mean():.4f}")
        print(f"  Std:  {cv_scores.std():.4f}")
        print(f"  Scores: {[f'{s:.4f}' for s in cv_scores]}")

        # Final fit on all data
        self.pipeline.fit(texts, labels)
        self._is_trained = True

        return {
            "cv_mean_accuracy": float(cv_scores.mean()),
            "cv_std_accuracy": float(cv_scores.std()),
            "cv_scores": cv_scores.tolist(),
        }

    # ----- prediction ------------------------------------------------------

    def predict(self, text: str) -> Dict:
        """
        Predict the category of a single evidence text.

        Returns
        -------
        dict
            ``predicted_category``, ``confidence``, and ``top_3_categories``
            with individual scores.
        """
        if not self._is_trained:
            raise RuntimeError("Classifier has not been trained. Call train() first.")

        proba = self.pipeline.predict_proba([text])[0]
        classes = self.pipeline.classes_
        sorted_idx = np.argsort(proba)[::-1]

        top_3 = [
            {"category": classes[i], "score": float(proba[i])}
            for i in sorted_idx[:3]
        ]

        return {
            "predicted_category": classes[sorted_idx[0]],
            "confidence": float(proba[sorted_idx[0]]),
            "top_3_categories": top_3,
        }

    # ----- evaluation ------------------------------------------------------

    def evaluate(self, test_texts: List[str], test_labels: List[str]) -> Dict:
        """
        Evaluate the classifier on a held-out test set.

        Returns
        -------
        dict
            ``classification_report`` (str), ``confusion_matrix`` (list),
            ``accuracy`` (float), ``f1_macro`` (float).
        """
        if not self._is_trained:
            raise RuntimeError("Classifier has not been trained. Call train() first.")

        preds = self.pipeline.predict(test_texts)
        report = classification_report(test_labels, preds, target_names=self.CATEGORIES)
        cm = confusion_matrix(test_labels, preds, labels=self.CATEGORIES)
        acc = accuracy_score(test_labels, preds)
        f1 = f1_score(test_labels, preds, average="macro")

        return {
            "classification_report": report,
            "confusion_matrix": cm.tolist(),
            "accuracy": float(acc),
            "f1_macro": float(f1),
        }

    # ----- keyword extraction ----------------------------------------------

    def extract_keywords(self, text: str, n: int = 10) -> List[str]:
        """
        Extract the top-*n* TF-IDF keywords from *text*.

        Uses the fitted TF-IDF vectoriser from the pipeline. If the pipeline
        has not been trained, a standalone vectoriser is fitted on the input.

        Parameters
        ----------
        text : str
            Input document text.
        n : int
            Number of keywords to return.

        Returns
        -------
        list[str]
            Top keywords ordered by TF-IDF weight (descending).
        """
        if self._is_trained:
            tfidf: TfidfVectorizer = self.pipeline.named_steps["tfidf"]
        else:
            tfidf = TfidfVectorizer(max_features=10_000, ngram_range=(1, 2))
            tfidf.fit([text])

        vec = tfidf.transform([text])
        feature_names = np.array(tfidf.get_feature_names_out())
        sorted_idx = np.argsort(vec.toarray()[0])[::-1]
        return feature_names[sorted_idx[:n]].tolist()

    # ----- persistence -----------------------------------------------------

    def save(self, path: str) -> None:
        """Save the trained model to *path* using pickle."""
        if not self._is_trained:
            raise RuntimeError("Classifier has not been trained. Call train() first.")
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "wb") as f:
            pickle.dump({"pipeline": self.pipeline}, f)
        print(f"Model saved to {path}")

    def load(self, path: str) -> None:
        """Load a previously saved model from *path*."""
        with open(path, "rb") as f:
            data = pickle.load(f)
        self.pipeline = data["pipeline"]
        self._is_trained = True
        print(f"Model loaded from {path}")


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("Generating synthetic training data...")
    texts, labels = generate_training_data(n_per_class=200)
    print(f"Generated {len(texts)} samples across {len(set(labels))} categories.\n")

    clf = ForensicClassifier()
    clf.train(texts, labels)

    # Quick demo prediction
    sample = "Suspicious wire transfer of $50,000 from account 1234567890 to offshore bank."
    result = clf.predict(sample)
    print(f"\nSample prediction:")
    print(f"  Text: {sample[:80]}...")
    print(f"  Category: {result['predicted_category']}")
    print(f"  Confidence: {result['confidence']:.4f}")
    print(f"  Keywords: {clf.extract_keywords(sample, n=5)}")
