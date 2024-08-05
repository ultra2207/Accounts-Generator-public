def read_proxies(file_path):
    with open(file_path, 'r') as file:
        proxies = file.readlines()
    proxies = [proxy.strip() for proxy in proxies]
    return proxies

def write_sage_proxies(file_path, sage_proxies):
    with open(file_path, 'w') as file:
        for proxy in sage_proxies:
            file.write(f"{proxy}\n")

def main():
    original_file = 'zoriginal_proxies.txt'
    sage_file = 'zsage_proxies.txt'
    
    # Read original proxies
    proxies = read_proxies(original_file)
    
    # Check the number of proxies
    num_proxies = len(proxies)
    if num_proxies > 10:
        raise ValueError(f"Number of proxies exceeded: {num_proxies}. Maximum allowed is 10.")
    
    # Ask for the total number of proxies needed
    while True:
        total_proxies_needed = int(input(f"Enter the total number of proxies needed (must be a multiple of {num_proxies}): "))
        if total_proxies_needed % num_proxies == 0:
            break
        else:
            print(f"Invalid input. The number must be a multiple of {num_proxies}.")

    # Generate the sage proxies
    sage_proxies = []
    multiplier = total_proxies_needed // num_proxies

    for i in range(multiplier):
        offset = i * 10
        for j in range(num_proxies):
            index = j
            proxy = proxies[index]
            username = f"username{offset + index}"
            password = f"password{offset + index}"
            sage_proxy = f"http://{username}:{password}@{proxy}"
            sage_proxies.append(sage_proxy)
    
    # Save the sage proxies
    write_sage_proxies(sage_file, sage_proxies)
    print(f"Sage proxies saved to {sage_file}")

if __name__ == "__main__":
    main()
