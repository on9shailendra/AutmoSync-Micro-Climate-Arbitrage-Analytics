
import json
from pathlib import Path
from confluent_kafka import Consumer, KafkaException

TOPIC = "container_telemetry"
EXPECTED_MESSAGES = 11520

consumer = Consumer({
    "bootstrap.servers": "localhost:9092",
    "group.id": "atmosync-consumer-group-test",
    "auto.offset.reset": "earliest",
    "enable.auto.commit": False
})

consumer.subscribe([TOPIC])

output_file = Path("AtmoSync_Data") / "kafka_received.jsonl"
output_file.parent.mkdir(parents=True, exist_ok=True)

received = 0
empty_polls = 0

print("Waiting for Kafka messages...")

try:
    with open(output_file, "w", encoding="utf-8") as f:

        while received < EXPECTED_MESSAGES:
            msg = consumer.poll(1.0)

            if msg is None:
                empty_polls += 1

                if empty_polls >= 10:
                    print("No new messages. Stopping.")
                    break

                continue

            if msg.error():
                raise KafkaException(msg.error())

            empty_polls = 0

            record = json.loads(msg.value().decode("utf-8"))

            f.write(json.dumps(record) + "\n")
            received += 1

            if received % 1000 == 0:
                print(f"Received: {received}")

finally:
    consumer.close()

print("\nConsumer completed!")
print("Total messages received:", received)
print("Saved file:", output_file)

