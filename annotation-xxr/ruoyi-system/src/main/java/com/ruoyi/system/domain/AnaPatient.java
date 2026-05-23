package com.ruoyi.system.domain;

import com.baomidou.mybatisplus.annotation.IdType;
import com.baomidou.mybatisplus.annotation.TableField;
import com.baomidou.mybatisplus.annotation.TableId;
import com.github.jeffreyning.mybatisplus.anno.MppMultiId;
import lombok.Data;
import lombok.Getter;
import lombok.Setter;
import org.apache.commons.lang3.builder.ToStringBuilder;
import org.apache.commons.lang3.builder.ToStringStyle;
import com.ruoyi.common.annotation.Excel;
import com.ruoyi.common.core.domain.BaseEntity;

import javax.servlet.annotation.MultipartConfig;
import java.util.ArrayList;
import java.util.List;


@Data
public class AnaPatient extends BaseEntity {
    @TableField(exist = false)
    private static final long serialVersionUID = 1L;

    /**
     * 唯一标识
     */
    @TableId(value = "id", type = IdType.ASSIGN_ID)
    private Long id;

    /**
     * 患者姓名
     */
    @Excel(name = "患者姓名")
    private String patientName;

    /**
     * 住院号，唯一
     */
    @Excel(name = "住院号，唯一")
    private String admissionNumber;

    /**
     * 病理号
     */
    @Excel(name = "病理号")
    @MppMultiId
    private String pathologyNumber;

    /**
     * 年龄
     */
    @Excel(name = "年龄")
    private Integer age;

    /**
     * 标注状态,( 0:未标注，1:已标注 )
     */
    @Excel(name = "标注状态,( 0:未标注，1:已标注 )")
    private String annotationState;

    @Excel(name = "影像类型")
    private Integer imageType;
    /**
     * 审核状态 (0:未审核, 1:已审核)(废除)
     */
//    @Excel(name = "审核状态 (0:未审核, 1:已审核)")
    @Deprecated
    private String verifyState;

    /**
     * 科室
     */
    @Excel(name = "科室")
    private String department;

    /**
     * 检查项目
     */
    @Excel(name = "检查项目")
    private String checkItem;

    /**
     * 病区
     */
    @Excel(name = "病区")
    private String ward;

    /**
     * 删除标志（0存在 2删除）
     */
    @Excel(name = "删除标志", readConverterExp = "0=存在,2=删除")
    private String delFlag;

    @Excel(name = "医生id")
    private Long userId;

    private String caseIndex;

    /**
     * 多状态查询条件字段
     */
    @TableField(exist = false)
    private List<String> stateList;
    private String dataTag;
    @TableField(exist = false)
    private List<Long> dataTagList;
    @TableField(exist = false)
    List<AnaSection> sections;
    @TableField(value = "data_set")
    Long dataSet;
    String jsonData;




    public void setDataTag(String dataTag) {
        if (dataTag == null) return;
        this.dataTag = dataTag;
        String cleanInput = dataTag.replaceAll("[\\[\\] ]", "");

        String[] numbersArray = cleanInput.split(",");

        List<Long> numbersList = new ArrayList<>();

        for (String number : numbersArray) {
            try {
                numbersList.add(Long.parseLong(number));
            }
            catch (Exception e) {
                //
            }
        }
        this.dataTagList = numbersList;
    }

    public void setDataTagList(List<Long> dataTagList) {
        if (dataTagList == null) return;
        this.dataTag = dataTagList.toString().replaceAll("[\\[\\] ]", "");
        this.dataTagList = dataTagList;
    }

    public List<Long> getDataTagList() {
        return dataTagList == null ? new ArrayList<>() : dataTagList;
    }


}
