# RF-Locust

RF-Locust is a performance testing tool that lets you write **Robot Framework** test scenarios and run them as **Locust** load tests.  
Instead of writing raw Locust Python scripts, you write Robot Framework test cases (*.robot*) and this tool **generates the corresponding Locust load test code** and executes it through Robot.

---

## 🚀 Key Idea

This project integrates:

- **Robot Framework** — a generic, keyword-driven test automation framework widely used for acceptance and integration testing.
- **Locust** — a scalable Python-based load testing tool with a real-time web UI for performance metrics.

With RF-Locust, you can define performance test scenarios in familiar Robot syntax and RF-Locust will *take care of creating a Locust test file* and running the load test under the hood.

---

## 📁 Repository Structure

```

rf-locust/
├── robot/               # Robot Framework .robot scenarios
│   ├── sample.robot     # Example performance test scenario
│   └── ...
├── utils/               # Helpers & utilities used for integration
├── requirements.txt     # Python dependencies
├── .gitignore
└── README.md            # This documentation

````

---

## 🛠 Prerequisites

Install dependencies using pip:

```bash
pip install -r requirements.txt
````

This installs Locust, Robot Framework, and other helper libraries required to generate and run Locust tests.

---

## 📘 Writing Performance Scenarios

Create or edit a `.robot` test file under `robot/`. Your test cases describe the performance test using Robot keywords.
For example, a `sample.robot` might include test cases that perform HTTP requests or other operations as part of a performance scenario.

(The tool will internally convert the Robot test into a Locust test based on Robot keywords.)

---

## ▶️ Running Performance Tests

Once your `.robot` file is ready, run the performance tests using:

```bash
robot robot/sample.robot
```

This command:

1. Parses the Robot `.robot` test file in the `robot/` directory.
2. Translates it into Locust test code.
3. Executes the generated Locust test suite through Robot.

---

## 🧪 Sample Workflow

1. Open `robot/sample.robot` and define your performance tests.

2. Run:

   ```bash
   robot robot/sample.robot
   ```

3. Visit the Generated Locust web UI to check the performance metrics after the test.

---

## 📈 Use Cases

RF-Locust is helpful when:

* You want to express load tests in Robot Framework syntax instead of Locust Python code.
* You need to reuse Robot test libraries and keywords in a performance testing context.
* You prefer a higher-level abstraction for load test design without hand-writing Locust classes.

---

## 🤝 Contributing

Contributions are welcome!

1. Fork the repository.
2. Create a feature branch (`git checkout -b feature/xyz`).
3. Add enhancements, tests, or docs.
4. Submit a Pull Request.
