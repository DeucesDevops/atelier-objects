package com.portfolio.payment;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.kafka.core.KafkaTemplate;

import static org.junit.jupiter.api.Assertions.assertNotNull;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.NONE, properties = {
    "spring.datasource.url=jdbc:h2:mem:payment;DB_CLOSE_DELAY=-1",
    "spring.datasource.driver-class-name=org.h2.Driver",
    "spring.jpa.hibernate.ddl-auto=create-drop"
})
class PaymentContextTests {
    @Autowired KafkaTemplate<?, ?> kafka;
    @Autowired PaymentController controller;

    @Test void startsWithKafkaAutoConfiguration() {
        assertNotNull(kafka);
        assertNotNull(controller);
    }
}
