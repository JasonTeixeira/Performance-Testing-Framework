#!/usr/bin/env python3
"""
Quick-start script for running performance tests.
Makes it easy to run different test scenarios without memorizing Locust commands.
"""

import click
import subprocess
import sys
from pathlib import Path

# Test scenarios with their configs
SCENARIOS = {
    "basic": {
        "file": "locustfiles/api_load_test.py",
        "user_class": "APIUser",
        "users": 10,
        "spawn_rate": 2,
        "duration": "2m",
        "description": "Basic load test with realistic user behavior"
    },
    "spike": {
        "file": "locustfiles/api_load_test.py",
        "user_class": "SpikeTestUser",
        "users": 100,
        "spawn_rate": 50,
        "duration": "1m",
        "description": "Spike test - sudden traffic burst"
    },
    "endurance": {
        "file": "locustfiles/api_load_test.py",
        "user_class": "EnduranceTestUser",
        "users": 20,
        "spawn_rate": 1,
        "duration": "10m",
        "description": "Endurance test - sustained load over time"
    },
    "stress": {
        "file": "locustfiles/api_load_test.py",
        "user_class": "APIUser",
        "users": 500,
        "spawn_rate": 10,
        "duration": "5m",
        "description": "Stress test - find breaking point"
    }
}


@click.group()
def cli():
    """Performance Testing Framework - Easy test execution"""
    pass


@cli.command()
def list():
    """List available test scenarios."""
    click.echo("\n📊 Available Test Scenarios:\n")
    for name, config in SCENARIOS.items():
        click.echo(f"  {click.style(name, fg='green', bold=True)}")
        click.echo(f"    {config['description']}")
        click.echo(f"    Users: {config['users']}, Duration: {config['duration']}\n")


@cli.command()
@click.argument('scenario', type=click.Choice(list(SCENARIOS.keys())))
@click.option('--host', default='http://localhost:8000', help='Target host URL')
@click.option('--users', type=int, help='Override number of users')
@click.option('--headless', is_flag=True, help='Run without web UI')
def run(scenario, host, users, headless):
    """Run a specific performance test scenario."""
    
    config = SCENARIOS[scenario]
    
    # Build locust command
    cmd = [
        "locust",
        "-f", config["file"],
        "--host", host,
        "--users", str(users or config["users"]),
        "--spawn-rate", str(config["spawn_rate"]),
        "--run-time", config["duration"],
    ]
    
    # Add user class if specified
    if "user_class" in config:
        cmd.extend(["--class-name", config["user_class"]])
    
    # Headless or web UI
    if headless:
        cmd.append("--headless")
        cmd.extend(["--html", f"reports/{scenario}_report.html"])
    
    click.echo(f"\n🚀 Running {click.style(scenario, fg='green', bold=True)} scenario")
    click.echo(f"   Target: {host}")
    click.echo(f"   Users: {users or config['users']}")
    click.echo(f"   Duration: {config['duration']}\n")
    
    if not headless:
        click.echo("📊 Web UI will open at: http://localhost:8089\n")
    
    try:
        subprocess.run(cmd, check=True)
        click.echo(f"\n✅ Test complete! Check reports/ for results")
    except subprocess.CalledProcessError as e:
        click.echo(f"\n❌ Test failed: {e}", err=True)
        sys.exit(1)
    except KeyboardInterrupt:
        click.echo("\n\n⚠️  Test interrupted by user")
        sys.exit(0)


@cli.command()
@click.option('--host', default='http://localhost:8000', help='Target host URL')
@click.option('--users', default=10, help='Number of concurrent users')
@click.option('--spawn-rate', default=2, help='Users to spawn per second')
def interactive(host, users, spawn_rate):
    """
    Start interactive mode with web UI.
    Good for experimenting and watching real-time results.
    """
    click.echo(f"\n🎮 Starting interactive mode...")
    click.echo(f"   Target: {host}")
    click.echo(f"   Web UI: http://localhost:8089\n")
    
    cmd = [
        "locust",
        "-f", "locustfiles/api_load_test.py",
        "--host", host,
        "--users", str(users),
        "--spawn-rate", str(spawn_rate)
    ]
    
    try:
        subprocess.run(cmd)
    except KeyboardInterrupt:
        click.echo("\n\n⚠️  Stopped by user")


@cli.command()
@click.argument('host')
def quick(host):
    """
    Quick smoke test - 30 seconds with 5 users.
    Perfect for checking if target is responding.
    """
    click.echo(f"\n⚡ Running quick smoke test against {host}...\n")
    
    cmd = [
        "locust",
        "-f", "locustfiles/api_load_test.py",
        "--host", host,
        "--users", "5",
        "--spawn-rate", "1",
        "--run-time", "30s",
        "--headless",
        "--only-summary"
    ]
    
    try:
        subprocess.run(cmd, check=True)
        click.echo(f"\n✅ Smoke test passed!")
    except subprocess.CalledProcessError:
        click.echo(f"\n❌ Smoke test failed - check if target is running", err=True)
        sys.exit(1)


if __name__ == '__main__':
    cli()
