CREATE TABLE IF NOT EXISTS Symbols (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(255) UNIQUE NOT NULL,
    market_cap FLOAT NOT NULL
);

CREATE TABLE IF NOT EXISTS Prices (
    id INT AUTO_INCREMENT PRIMARY KEY,
    symbol_id INT NOT NULL,
    value FLOAT NOT NULL,
    time DATETIME NOT NULL,
    FOREIGN KEY (symbol_id) REFERENCES Symbols(id),
    UNIQUE(symbol_id, time)
);

CREATE INDEX idx_symbols_name ON Symbols(name);
CREATE INDEX idx_prices_symbol_time ON Prices(symbol_id, time);
CREATE INDEX idx_prices_time ON Prices(time);
