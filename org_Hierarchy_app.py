class Task:
    def __init__(self, tid, title, skill, load):
        self.tid = tid
        self.title = title
        self.skill = skill
        self.load = load


class Employee:
    def __init__(self, eid, name, role, dept, capacity=0, skills=None):
        self.eid = eid
        self.name = name
        self.role = role
        self.dept = dept
        self.capacity = capacity
        self.skills = skills or []
        self.available = True
        self.tasks = []
        self.boss = None
        self.reports = []

    def load(self):
        return sum(t.load for t in self.tasks)

    def spare(self):
        return self.capacity - self.load()


class Org:
    def __init__(self):
        self.root = None
        self.emps = {}
        self.unassigned = []

    def add(self, emp, boss_id=None):
        if boss_id is None:
            self.root = emp
        else:
            emp.boss = self.emps[boss_id]
            emp.boss.reports.append(emp)
        self.emps[emp.eid] = emp

    def subordinates(self, eid):
        result = []
        for r in self.emps[eid].reports:
            result.append(r)
            result.extend(self.subordinates(r.eid))
        return result

    def chain(self, eid):
        path = []
        e = self.emps[eid]
        while e:
            path.append(e)
            e = e.boss
        return path

    def lca(self, a, b):
        a_chain = self.chain(a)
        for e in self.chain(b):
            if e in a_chain:
                return e

    def transfer(self, eid, new_boss_id):
        emp = self.emps[eid]
        new_boss = self.emps[new_boss_id]
        if emp is self.root:
            return "Rejected: the Director cannot be moved"
        if emp is new_boss:
            return "Rejected: " + emp.name + " cannot report to themselves"
        # new boss sitting below the employee would create a cycle
        if emp in self.chain(new_boss_id):
            return "Rejected: " + new_boss.name + " already works under " + emp.name + " (cycle)"
        emp.boss.reports.remove(emp)
        new_boss.reports.append(emp)
        emp.boss = new_boss
        return "Done: " + emp.name + " now reports to " + new_boss.name

    def dept_totals(self):
        totals = {}
        for e in self.emps.values():
            d = totals.setdefault(e.dept, {"staff": 0, "load": 0, "capacity": 0})
            d["staff"] += 1
            d["load"] += e.load()
            d["capacity"] += e.capacity
        return totals

    def overloaded(self):
        return [e for e in self.emps.values() if e.load() > e.capacity]

    def find_peer(self, emp, task):
        best = None
        for p in emp.boss.reports:
            if p is emp or not p.available:
                continue
            if task.skill in p.skills and p.spare() >= task.load:
                if best is None or p.spare() > best.spare():
                    best = p
        return best

    def move(self, emp, task, reason, log):
        peer = self.find_peer(emp, task)
        emp.tasks.remove(task)
        if peer:
            peer.tasks.append(task)
        else:
            self.unassigned.append((task, emp.name, reason))
        log.append((task, emp, peer, reason))

    def redistribute(self):
        log = []
        for e in list(self.emps.values()):
            if not e.available:
                for t in list(e.tasks):
                    self.move(e, t, "unavailable", log)
        for e in list(self.emps.values()):
            if e.available and e.load() > e.capacity:
                # shed the biggest tasks first
                for t in sorted(e.tasks, key=lambda t: -t.load):
                    if e.load() <= e.capacity:
                        break
                    self.move(e, t, "overloaded", log)
        return log

    def show(self, emp=None, level=0):
        emp = emp or self.root
        line = "    " * level + "- " + emp.name + " (" + emp.role + ")"
        if emp.capacity:
            line += " " + str(emp.load()) + "/" + str(emp.capacity)
        if not emp.available:
            line += " [UNAVAILABLE]"
        print(line)
        for r in emp.reports:
            self.show(r, level + 1)


def print_audit(org):
    for dept, d in org.dept_totals().items():
        print(dept + ": load " + str(d["load"]) + " / capacity " + str(d["capacity"]) +
              " (" + str(d["staff"]) + " staff)")
    print("Overloaded:")
    over = org.overloaded()
    if not over:
        print("  none")
    for e in over:
        print("  " + e.name + ": " + str(e.load()) + "/" + str(e.capacity) +
              ", excess " + str(e.load() - e.capacity))


def sample_org():
    org = Org()
    org.add(Employee("E01", "Alric", "Director", "Executive"))
    org.add(Employee("E02", "Anchit", "VP Engineering", "Engineering"), "E01")
    org.add(Employee("E03", "Akash", "VP Sales", "Sales"), "E01")
    org.add(Employee("E04", "Kiran", "Backend Manager", "Engineering"), "E02")
    org.add(Employee("E05", "Sunita", "Frontend Manager", "Engineering"), "E02")
    org.add(Employee("E06", "Gita", "Sales Manager", "Sales"), "E03")
    org.add(Employee("E07", "Arjun", "Engineer", "Engineering", 40, ["python", "sql"]), "E04")
    org.add(Employee("E08", "Bhavna", "Engineer", "Engineering", 40, ["python", "devops"]), "E04")
    org.add(Employee("E09", "Chirag", "Engineer", "Engineering", 30, ["python", "sql"]), "E04")
    org.add(Employee("E10", "Divya", "Engineer", "Engineering", 40, ["java"]), "E04")
    org.add(Employee("E11", "Esha", "Developer", "Engineering", 40, ["react", "css"]), "E05")
    org.add(Employee("E12", "Farhan", "Developer", "Engineering", 35, ["react"]), "E05")
    org.add(Employee("E13", "Harsh", "Executive", "Sales", 40, ["negotiation", "crm"]), "E06")
    org.add(Employee("E14", "Isha", "Executive", "Sales", 40, ["crm"]), "E06")

    tasks = [
        ("E07", Task("T01", "API refactor", "python", 25)),
        ("E07", Task("T02", "Query tuning", "sql", 20)),
        ("E07", Task("T03", "Bug triage", "python", 10)),
        ("E08", Task("T04", "CI pipeline", "devops", 15)),
        ("E08", Task("T05", "Data service", "python", 10)),
        ("E09", Task("T06", "Unit tests", "python", 12)),
        ("E10", Task("T07", "Billing module", "java", 28)),
        ("E10", Task("T08", "Code review", "java", 20)),
        ("E11", Task("T09", "Dashboard UI", "react", 30)),
        ("E12", Task("T10", "Design system", "react", 20)),
        ("E13", Task("T11", "Enterprise deal", "negotiation", 30)),
        ("E13", Task("T12", "CRM cleanup", "crm", 15)),
        ("E14", Task("T13", "Lead follow-up", "crm", 22)),
    ]
    for eid, t in tasks:
        org.emps[eid].tasks.append(t)
    return org


MENU = """
1  Add employee
2  Add task
3  Show hierarchy
4  Reporting chain of an employee
5  Subordinates of an employee
6  Nearest common boss of two employees
7  Transfer employee to a new supervisor
8  Mark employee available / unavailable
9  Workload audit
10 Redistribute tasks
11 Show unassigned tasks
12 Load sample data
0  Exit
"""


def ask_emp(org, text):
    eid = input(text).strip().upper()
    if eid not in org.emps:
        print("No employee with id", eid)
        return None
    return eid


def ask_number(text):
    try:
        return int(input(text))
    except ValueError:
        print("Please enter a whole number")
        return None


def add_employee(org):
    eid = input("Employee id: ").strip().upper()
    if not eid or eid in org.emps:
        print("Id is empty or already used")
        return
    name = input("Name: ").strip()
    role = input("Role: ").strip()
    dept = input("Department: ").strip()
    boss_id = None
    if org.root is None:
        print("This is the first employee, so they become the Director")
    else:
        boss_id = ask_emp(org, "Supervisor id: ")
        if boss_id is None:
            return
    capacity, skills = 0, []
    if input("Does this person take tasks? (y/n): ").lower() == "y":
        capacity = ask_number("Max capacity: ")
        if capacity is None:
            return
        skills = [s.strip() for s in input("Skills (comma separated): ").split(",") if s.strip()]
    org.add(Employee(eid, name, role, dept, capacity, skills), boss_id)
    print("Added", name)


def add_task(org):
    eid = ask_emp(org, "Assign to employee id: ")
    if eid is None:
        return
    tid = input("Task id: ").strip().upper()
    title = input("Title: ").strip()
    skill = input("Skill needed: ").strip()
    load = ask_number("Load: ")
    if load is None:
        return
    org.emps[eid].tasks.append(Task(tid, title, skill, load))
    print("Task added to", org.emps[eid].name)


def main():
    org = Org()
    print("Organization Hierarchy System")
    while True:
        print(MENU)
        choice = input("Choose an option: ").strip()

        if choice == "0":
            break
        elif choice == "1":
            add_employee(org)
        elif choice == "2":
            add_task(org)
        elif org.root is None and choice != "12":
            print("The organization is empty. Add the Director first (option 1) or load sample data (12).")
        elif choice == "3":
            org.show()
        elif choice == "4":
            eid = ask_emp(org, "Employee id: ")
            if eid:
                print(" -> ".join(e.name + " (" + e.role + ")" for e in org.chain(eid)))
        elif choice == "5":
            eid = ask_emp(org, "Employee id: ")
            if eid:
                subs = org.subordinates(eid)
                print(", ".join(e.name for e in subs) if subs else "No subordinates")
        elif choice == "6":
            a = ask_emp(org, "First employee id: ")
            b = ask_emp(org, "Second employee id: ") if a else None
            if a and b:
                print("Nearest common boss:", org.lca(a, b).name)
        elif choice == "7":
            eid = ask_emp(org, "Employee to move: ")
            boss = ask_emp(org, "New supervisor id: ") if eid else None
            if eid and boss:
                print(org.transfer(eid, boss))
        elif choice == "8":
            eid = ask_emp(org, "Employee id: ")
            if eid:
                emp = org.emps[eid]
                emp.available = not emp.available
                print(emp.name, "is now", "available" if emp.available else "unavailable")
        elif choice == "9":
            print_audit(org)
        elif choice == "10":
            log = org.redistribute()
            if not log:
                print("Nothing to redistribute")
            for task, src, dest, reason in log:
                target = dest.name if dest else "UNASSIGNED"
                print(task.tid, task.title, "|", src.name, "->", target, "(" + reason + ")")
        elif choice == "11":
            if not org.unassigned:
                print("No unassigned tasks")
            for task, origin, reason in org.unassigned:
                print(task.tid, task.title, "needs", task.skill, "- from", origin)
        elif choice == "12":
            org = sample_org()
            print("Sample data loaded")
        else:
            print("Invalid option")


main()