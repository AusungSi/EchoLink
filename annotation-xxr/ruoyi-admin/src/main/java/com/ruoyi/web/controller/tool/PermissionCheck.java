package com.ruoyi.web.controller.tool;

import com.ruoyi.common.annotation.Anonymous;
import org.springframework.validation.annotation.Validated;

import java.lang.annotation.*;

@Validated
@Target({ElementType.TYPE, ElementType.METHOD})
@Retention(RetentionPolicy.RUNTIME)
@Documented
@Anonymous
public @interface PermissionCheck {
    int value() default 0;
}
