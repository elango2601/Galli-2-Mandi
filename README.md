# Agricultural Supply Chain Transparency Application

This project is a Streamlit application designed to enhance transparency in the agricultural supply chain using blockchain technology. It allows users to track agricultural produce from farm to table, ensuring authenticity and accountability at every stage.

## Project Structure

```
agri-supplychain-streamlit
├── src
│   ├── app.py                # Main entry point of the Streamlit application
│   ├── blockchain
│   │   └── ledger.py         # Implementation of the blockchain ledger
│   ├── supplychain
│   │   └── tracking.py       # Tracking of agricultural produce
│   └── types
│       └── index.py          # Data types and interfaces used in the application
├── requirements.txt          # Project dependencies
└── README.md                 # Documentation for the project
```

## Setup Instructions

1. Clone the repository:
   ```
   git clone <repository-url>
   cd agri-supplychain-streamlit
   ```

2. Install the required dependencies:
   ```
   pip install -r requirements.txt
   ```

3. Run the Streamlit application:
   ```
   streamlit run src/app.py
   ```

## Usage Guidelines

- Upon running the application, users will be able to input details about agricultural produce and track its journey through the supply chain.
- The application provides a user-friendly interface to view the history of produce, including its status and location at various points in the supply chain.

## Features

- **Blockchain Ledger**: Ensures secure and transparent transactions for agricultural produce.
- **Produce Tracking**: Monitors the status and location of produce throughout the supply chain.
- **Data Standardization**: Utilizes defined data types for consistency in data handling.

## Contributing

Contributions are welcome! Please submit a pull request or open an issue for any enhancements or bug fixes.